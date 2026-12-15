#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
房天下二手房采集器 v2 —— 面向几万条样本的规模化版本（2026-11-30）
==================================================================
相对 v1 的改动：
  1) 支持 --start-page 断点续跑；--pages 可设到 200（实测 200 页仍返回新房源）；
  2) 自动发现每个城市的有效区域码（/house-a0129/ 这类），支持区域 × 多页矩阵；
     v1 用的 a01/a02 是无效码，实际被站点忽略并返回默认首页；
  3) 页间等待参数化并可压缩到亚秒级（保持随机抖动，不做并发），
     详情页补字段默认关闭（--detail-limit 0），单位时间产出大幅提升；
  4) 触发风控时加长等待并重试一次，连续 3 页无新增自动结束该城；
  5) 每 20 页打印累计进度，便于长任务观察。

输出：~/housing-data/raw/<城市>/<日期>/<批次>/fang.jsonl（JSONL，追加写）
跨批次按 detail_url 全局去重，历史已收录的房源不会重复落盘。

运行示例：
  python fang_crawl.py --cities 成都,北京,上海 --pages 80 \
      --areas auto --auto-areas 10 --area-pages 8 --detail-limit 0 \
      --batch 2026-11-P2 --max-total 60000
"""
import os
import re
import json
import time
import random
import argparse
import datetime as dt
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

# 实测可用的房天下城市站（2026-11-30 探测）；
# wh / xa / su DNS 不通，nj 跳转到新房频道，已剔除
CITY_SLUG = {
    "成都": "cd", "北京": "bj", "上海": "sh", "广州": "gz", "深圳": "sz",
    "杭州": "hz", "重庆": "cq", "天津": "tj", "郑州": "zz", "长沙": "cs",
    "青岛": "qd",
}
DEFAULT_FOCUS = ["成都", "北京", "上海", "广州", "深圳", "杭州",
                 "重庆", "天津", "郑州", "长沙", "青岛"]

JS_LIST = r"""() => {
  const out = [];
  document.querySelectorAll('dd').forEach(dd => {
    const a = dd.querySelector('h4 a[href*="/chushou/"]');
    if (!a) return;
    const card = dd.parentElement;
    const txt = card ? card.innerText : dd.innerText;
    const tel = dd.querySelector('p.tel_shop');
    const add = dd.querySelector('p.add_shop');
    const img = card ? card.querySelector('img') : null;
    const mt = txt.match(/([0-9]+(?:\.[0-9]+)?)\s*万/);
    const mu = txt.match(/([0-9,]+)\s*元\s*\/\s*(?:㎡|平米|平方米)/);
    out.push({
      title: (a.getAttribute('title') || a.innerText || '').trim(),
      detail_url: a.href,
      house_info: tel ? tel.innerText.replace(/\s+/g, ' ').trim() : '',
      community: add && add.querySelector('a') ? add.querySelector('a').innerText.trim() : '',
      position_info: add && add.querySelector('span') ? add.querySelector('span').innerText.trim() : '',
      total_price: mt ? mt[1] : '',
      unit_price: mu ? mu[1].replace(/,/g, '') : '',
      image_url: (() => {
        if (!img) return '';
        // 列表页图片多为懒加载：src/currentSrc 常是 loading160_120.gif 占位图。
        // 优先取 data-original 等真实地址；全都拿不到时宁可留空，不写占位图。
        const cand = [img.getAttribute('data-original'), img.getAttribute('data-src'),
                      img.getAttribute('data-lazy-src'), img.getAttribute('src2'),
                      img.getAttribute('data-img'), img.getAttribute('srcset'),
                      img.currentSrc, img.src];
        const ok = cand.find(v => v && !/loading|placeholder|blank|1x1/i.test(v));
        return ok ? ok.split(/[,\s]+/)[0] : '';
      })()
    });
  });
  return out;
}"""


def log(*a):
    print("[fang]", *a, flush=True)


def is_blocked(page):
    u = page.url
    if any(k in u for k in ("callback.58.com", "captcha", "verifycode", "antibot")):
        return True
    try:
        b = page.inner_text("body")[:300]
        if "访问过于频繁" in b or "请输入验证码" in b:
            return True
    except Exception:
        pass
    return False


def load_seen(root):
    """载入历史批次 detail_url，实现跨期、跨源去重。"""
    seen = set()
    for pat in ("*/*/raw.json", "*/*/*.jsonl", "*/*/*.json",
                "*/*/*/*.jsonl", "*/*/*/*.json"):
        for f in root.glob(pat):
            if "_combined" in str(f) or f.name.startswith("raw.json.bak"):
                continue
            try:
                with f.open(encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if not line:
                            continue
                        u = json.loads(line).get("detail_url")
                        if u:
                            seen.add(u)
            except Exception:
                pass
    return seen


def discover_areas(page, base, limit):
    """从城市列表页提取形如 /house-a0129/ 的真实区域码。"""
    try:
        page.goto(base + "/", wait_until="domcontentloaded", timeout=30000)
        try:
            page.wait_for_selector('a[href*="/chushou/"]', timeout=12000)
        except Exception:
            pass
        # 首屏返回 521 空壳，区域链接需等 JS 渲染完成后才有
        page.wait_for_timeout(1200)
        # CSS 属性选择器匹配的是 href 字面值（可能是相对路径），
        # 改用 DOM 读取解析后的绝对 URL，再正则提取纯区域码
        hrefs = page.evaluate("() => [...document.querySelectorAll('a')].map(a => a.href)")
        areas = []
        for u in hrefs:
            m = re.search(r"/house-(a\d+)(?:/|$)", str(u))
            if m and m.group(1) not in areas:
                areas.append(m.group(1))
        return areas[:limit]
    except Exception as e:
        log("区域发现失败: %s" % str(e)[:80])
        return []


def fetch_detail(page, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(700)
        body = page.inner_text("body")[:9000]
        if "验证" in body[:200] or "访问过于频繁" in body[:200]:
            return {}
        out = {}
        m = re.search(r"建筑年代\s*(\d{4})\s*年", body)
        if m:
            out["build_year"] = m.group(1)
        m = re.search(r"挂牌时间\s*(\d{4}-\d{2}-\d{2})", body)
        if m:
            out["listing_date"] = m.group(1)
        return out
    except Exception:
        return {}


def _norm_district(name):
    """折叠站点把商圈名与行政区名连写的重复前缀：青白江青白江区 -> 青白江区。"""
    m = re.fullmatch(r"(.{2,4}?)\1区", name or "")
    return m.group(1) + "区" if m else name


def parse_row(r, city, base, date_str, batch):
    hi = r.get("house_info") or ""
    parts = [p.strip() for p in hi.split("|")]
    layout = parts[0] if len(parts) > 0 else ""
    area = re.sub(r"[^0-9.]", "", parts[1]) if len(parts) > 1 else ""
    floor = parts[2] if len(parts) > 2 else ""
    orientation = parts[3] if len(parts) > 3 else ""

    pos = (r.get("position_info") or "").strip()
    # positionInfo 形如「大源 成都七中高新校区」：首段为商圈，后面可能带完整行政区名。
    # 旧逻辑用 re.search(r"([\u4e00-\u9fa5]{1,6}区)", pos) 最多只吃 6 个汉字，
    # 遇到 7 字以上的长名称会从第二个字开始匹配，把「成都七中高新校区」截成「都七中高新校区」。
    # 改为按空白/连接符切词后取整词，避免从名称中间截断。
    segs = [s for s in re.split(r"[\s\-—/]+", pos) if s]
    biz = segs[0] if segs else ""
    full_area = next(
        (s for s in segs if s.endswith("区") and re.fullmatch(r"[\u4e00-\u9fa5]{2,12}区", s)),
        "")
    if full_area:
        district = full_area
    else:
        # 无完整「区」结尾词时，从头锚定匹配短行政区名（不用 search，防止中间截断）
        m = re.match(r"^([\u4e00-\u9fa5]{2,4}区)", segs[-1]) if segs else None
        district = m.group(1) if m else (biz or "未知")
    district = _norm_district(district)

    url = urljoin(base + "/", r.get("detail_url") or "")
    img = r.get("image_url") or ""
    if img.startswith("//"):
        img = "https:" + img
    elif img and img.startswith("/"):
        img = urljoin(base + "/", img)

    return {
        "community": r.get("community") or "未知小区",
        "district": district,
        "biz_circle": biz or "未知商圈",
        "layout": layout,
        "area": area,
        "orientation": orientation,
        "floor": floor,
        "total_price": r.get("total_price") or "",
        "unit_price": r.get("unit_price") or "",
        "listing_date": date_str,
        "city": city,
        "source": "fang.com",
        "title": r.get("title") or "",
        "image_url": img,
        "detail_url": url,
        "favorite_count": 0,
        "view_count": 0,
        "crawl_date": date_str,
        "batch": batch,
        "source_platform": "fang.com",
        "build_year": "",
        "date_source": "snapshot",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities", default=",".join(DEFAULT_FOCUS))
    ap.add_argument("--pages", type=int, default=80, help="主列表翻到第几页")
    ap.add_argument("--start-page", type=int, default=1, help="断点续跑起始页")
    ap.add_argument("--areas", default="", help="auto 或逗号分隔区域码")
    ap.add_argument("--auto-areas", type=int, default=10, help="auto 模式下取多少个区域")
    ap.add_argument("--area-pages", type=int, default=8, help="每个区域翻页数")
    ap.add_argument("--detail-limit", type=int, default=0,
                    help="每城访问详情页数量，0 表示不抓（规模化时提速）")
    ap.add_argument("--batch", default="")
    ap.add_argument("--out-root", default="")
    ap.add_argument("--max-total", type=int, default=60000, help="全局新增上限")
    ap.add_argument("--render-min", type=float, default=0.35, help="页内渲染等待下限(秒)")
    ap.add_argument("--render-max", type=float, default=0.75, help="页内渲染等待上限(秒)")
    ap.add_argument("--gap-min", type=float, default=0.30, help="页间等待下限(秒)")
    ap.add_argument("--gap-max", type=float, default=0.80, help="页间等待上限(秒)")
    ap.add_argument("--block-cooldown", type=float, default=15,
                    help="触发风控后的冷却秒数（温和模式建议 15~30）")
    ap.add_argument("--city-cooldown", type=float, default=25,
                    help="城市之间的冷却秒数")
    ap.add_argument("--zero-stop", type=int, default=8,
                    help="连续多少页无新增提前结束该城")
    args = ap.parse_args()

    date_str = dt.date.today().strftime("%Y-%m-%d")
    batch = args.batch.strip() or ("P-" + date_str)
    root = Path(args.out_root) if args.out_root.strip() else (Path.home() / "housing-data" / "raw")
    cities = [c.strip() for c in args.cities.split(",") if c.strip() and c.strip() in CITY_SLUG]
    if not cities:
        log("无匹配城市，退出")
        return

    seen = load_seen(root)
    log("历史已收录 URL %d 条 | 批次 %s | 城市 %d 个" % (len(seen), batch, len(cities)))
    total_new = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled",
                  "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        ctx = browser.new_context(user_agent=UA,
                                  viewport={"width": 1440, "height": 900},
                                  locale="zh-CN")
        ctx.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
        page = ctx.new_page()
        page.set_default_timeout(10000)

        for city in cities:
            slug = CITY_SLUG[city]
            base = "https://%s.esf.fang.com" % slug
            out_dir = root / city / date_str / batch
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / "fang.jsonl"

            paths = ["/house/i3%d/" % i for i in range(args.start_page, args.pages + 1)]
            if args.areas.strip().lower() == "auto":
                codes = discover_areas(page, base, args.auto_areas)
                log("[%s] 自动发现区域码 %d 个: %s" % (city, len(codes), ",".join(codes)))
            else:
                codes = [a.strip() for a in args.areas.split(",") if a.strip()]
            for a in codes:
                for i in range(1, args.area_pages + 1):
                    paths.append("/house-%s/" % a if i == 1
                                 else "/house-%s/i3%d/" % (a, i))

            log("[%s] 待抓页面 %d 个（主列表 %d + 区域 %d×%d）"
                % (city, len(paths), args.pages - args.start_page + 1,
                   len(codes), args.area_pages))
            city_new = 0
            detail_used = 0
            consec_zero = 0
            with out_file.open("a", encoding="utf-8") as f:
                for idx, path in enumerate(paths, start=1):
                    if total_new >= args.max_total:
                        log("已达全局上限 %d，停止" % args.max_total)
                        break
                    rows = []
                    for attempt in (1, 2):
                        try:
                            page.goto(base + path, wait_until="domcontentloaded", timeout=30000)
                            try:
                                page.wait_for_selector('a[href*="/chushou/"]', timeout=8000)
                            except Exception:
                                pass
                            page.wait_for_timeout(int(random.uniform(
                                args.render_min, args.render_max) * 1000))
                            if is_blocked(page):
                                if attempt == 1:
                                    time.sleep(args.block_cooldown)
                                    continue
                                log("[%s] %s 触发风控，跳过" % (city, path))
                                break
                            rows = page.evaluate(JS_LIST)
                            break
                        except Exception as e:
                            if attempt == 2:
                                log("[%s] %s 异常: %s" % (city, path, str(e)[:90]))
                    new_cnt = 0
                    for r in rows:
                        key = r.get("detail_url")
                        if not key or key in seen:
                            continue
                        seen.add(key)
                        rec = parse_row(r, city, base, date_str, batch)
                        if detail_used < args.detail_limit:
                            d = fetch_detail(page, rec["detail_url"])
                            if d.get("build_year"):
                                rec["build_year"] = d["build_year"]
                            if d.get("listing_date"):
                                rec["listing_date"] = d["listing_date"]
                                rec["date_source"] = "detail"
                            detail_used += 1
                            time.sleep(random.uniform(0.6, 1.1))
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        new_cnt += 1
                        city_new += 1
                        total_new += 1
                    f.flush()
                    consec_zero = consec_zero + 1 if new_cnt == 0 else 0
                    if idx % 20 == 0 or new_cnt == 0:
                        log("[%s] %d/%d %s 新增 %d（城市 %d，全局 %d）"
                            % (city, idx, len(paths), path, new_cnt, city_new, total_new))
                    if consec_zero >= args.zero_stop:
                        log("[%s] 连续 %d 页无新增，提前结束"
                            % (city, args.zero_stop))
                        break
                    time.sleep(random.uniform(args.gap_min, args.gap_max))
                    if idx % 20 == 0:
                        time.sleep(2.0)
            log("[%s] 完成，新增 %d 条 -> %s" % (city, city_new, out_file))
            if args.city_cooldown > 0 and city != cities[-1]:
                log("城市间冷却 %g 秒" % args.city_cooldown)
                time.sleep(args.city_cooldown)
        browser.close()
    log("全部完成：本次新增 %d 条，批次 %s" % (total_new, batch))


if __name__ == "__main__":
    main()
