#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
链家真实二手房数据爬虫（多城市版）—— 基于 Playwright 无头浏览器
----------------------------------------------------------------
链家风控：列表深层页(pg2+)与行政区页会跳验证码/登录，仅"第1页"可稳定抓取。
策略：遍历多城市，每个城市用「多种排序 × 多种户型筛选」分别抓取第1页
      (各约30条、互不重复)，按详情页 URL 全局去重，从而放大真实房源样本。
2026-11-30 扩充改造：支持 --batch 期次标签、跨批次 URL 去重，写入
      crawl_date / batch / source_platform，输出改为 <城市>/<日期>/<批次>/raw.json；
      实测未登录首页候选池有限（成都约 65 条），深度扩容由 fang_crawl.py 承担。
每张卡片含真实封面图(链家CDN直链)、小区、商圈、户型、面积、朝向、楼层、总价、单价、挂牌日期。

字段(与 clean_job / house_listing 对齐):
  community, district, biz_circle, layout, area, orientation, floor,
  total_price, unit_price, listing_date, city, source, title, image_url, detail_url,
  favorite_count, view_count

小区名提取(关键):
  链家卡片 `div.positionInfo` 文本为 "小区名 - 商圈"(如 "滨江彼岸 - 犀浦")，
  而 `div.houseInfo a`(旧逻辑依赖的链接)当前多为空。
  故小区名 = positionInfo 以 "-" 分割的前半段；商圈 = 后半段；行政区由商圈映射补全。
"""
import os
import re
import json
import time
import argparse
import datetime as dt
from pathlib import Path

from playwright.sync_api import sync_playwright

# 城市中文名 -> 链家城市站 slug
DEFAULT_CITIES = {
    "成都": "cd", "北京": "bj", "上海": "sh", "广州": "gz", "深圳": "sz",
    "重庆": "cq", "杭州": "hz", "武汉": "wh", "南京": "nj", "西安": "xa",
    "天津": "tj", "苏州": "su", "长沙": "cs", "郑州": "zz", "青岛": "qd",
    "济南": "jn", "厦门": "xm", "福州": "fz", "合肥": "hf", "昆明": "km",
    "大连": "dl", "沈阳": "sy", "无锡": "wuxi", "宁波": "nb", "东莞": "dg",
    "佛山": "fs", "常州": "cz", "南通": "nt", "徐州": "xz", "嘉兴": "jx",
    "绍兴": "sx", "珠海": "zh", "中山": "zs",
    # 追加城市（第二批，进一步放大数据量）
    "石家庄": "sjz", "太原": "ty", "南宁": "nn", "长春": "cc", "南昌": "nc",
    "贵阳": "gy", "兰州": "lz", "海口": "hk", "唐山": "ts", "温州": "wz",
    "烟台": "yt", "保定": "bd", "廊坊": "lf", "潍坊": "wf", "镇江": "zj", "扬州": "yz",
}
# 排序维度（pg1 不同排序返回不同房源集合）
SORTS = ["default", "priceasc", "pricedesc", "areadasc", "areadesc", "hot", "time", "featured"]
# 户型筛选（2026-11-30 实测：未登录时 beds 等多被忽略，仅部分排序/价格参数
#           会切换候选池；保留组合以覆盖平台返回的全部首页集合）
ROOMS = ["1", "2", "3", "4"]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

# 商圈 -> 行政区 近似映射(成都为主；未命中时回退为商圈本名，保证各区都有真实区域标签)
BIZ_DISTRICT = {
    "春熙路": "锦江区", "盐市口": "锦江区", "九眼桥": "锦江区", "攀成钢": "锦江区",
    "三圣乡": "锦江区", "狮子山": "锦江区", "成龙路": "锦江区", "卓锦城": "锦江区",
    "川师": "锦江区", "牛市口": "锦江区", "东光": "锦江区", "合江亭": "锦江区", "水碾河": "锦江区", "红星路": "锦江区",
    "光华大道沿线": "青羊区", "金沙": "青羊区", "草市街": "青羊区", "宽窄巷子": "青羊区",
    "天府广场": "青羊区", "人民公园": "青羊区", "琴台路": "青羊区", "光华": "青羊区",
    "苏坡": "青羊区", "贝森": "青羊区", "内光华": "青羊区", "优品道": "青羊区",
    "青羊大道": "青羊区", "太升路": "青羊区", "八宝街": "青羊区", "中医学院": "青羊区",
    "桐梓林": "武侯区", "紫荆": "武侯区", "神仙树": "武侯区", "玉林": "武侯区",
    "红牌楼": "武侯区", "双楠": "武侯区", "外双楠": "武侯区", "棕北": "武侯区",
    "磨子桥": "武侯区", "跳伞塔": "武侯区", "川大": "武侯区", "簇桥": "武侯区",
    "机投镇": "武侯区", "高升桥": "武侯区", "武侯祠": "武侯区", "五大花园": "武侯区",
    "丽都": "武侯区", "科华路": "武侯区", "金花镇": "武侯区", "簇锦": "武侯区",
    "新川北": "高新区", "金融城": "高新区", "市一医院": "高新区", "天府长城": "高新区",
    "中海国际": "高新区", "大源": "高新区", "中和": "高新区", "芳草": "高新区", "紫竹": "高新区",
    "新北": "高新区", "元华": "高新区", "盛和": "高新区", "天华": "高新区", "益州": "高新区",
    "建设路": "成华区", "万象城": "成华区", "SM广场": "成华区", "驷马桥": "成华区",
    "万年场": "成华区", "双桥子": "成华区", "猛追湾": "成华区", "府青路": "成华区",
    "龙潭寺": "成华区", "保和": "成华区", "二仙桥": "成华区", "八里小区": "成华区",
    "桃蹊路": "成华区", "李家沱": "成华区", "崔家店": "成华区", "昭觉寺": "成华区",
    "五块石": "金牛区", "茶店子": "金牛区", "一品天下": "金牛区", "营门口": "金牛区",
    "抚琴": "金牛区", "九里堤": "金牛区", "交大路": "金牛区", "沙湾": "金牛区",
    "荷花池": "金牛区", "金牛万达": "金牛区", "花照壁": "金牛区", "黄忠": "金牛区",
    "西体路": "金牛区", "马鞍路": "金牛区", "人民北路": "金牛区", "火车北站": "金牛区",
    "华阳": "天府新区", "麓山": "天府新区", "锦江生态带": "天府新区", "南湖": "天府新区",
    "兴隆湖": "天府新区", "天府总部": "天府新区", "万安": "天府新区", "正兴": "天府新区",
    "海昌路": "天府新区", "广都": "天府新区", "雅居乐": "天府新区", "万科翡翠": "天府新区",
    "高新西": "高新西区", "百草路": "高新西区", "中海国际社区": "高新西区", "西芯大道": "高新西区",
    "双流": "双流区", "航空港": "双流区", "东升": "双流区", "蛟龙港": "双流区",
    "协和": "双流区", "公兴": "双流区", "怡心湖": "双流区", "西航港": "双流区",
    "温江": "温江区", "光华大道": "温江区", "花都": "温江区", "柳城": "温江区",
    "涌泉": "温江区", "公平": "温江区", "天府家园": "温江区",
    "郫县": "郫都区", "红光": "郫都区", "犀浦": "郫都区", "安靖": "郫都区",
    "团结": "郫都区", "郫筒": "郫都区", "德源": "郫都区", "西区大道": "郫都区",
    "龙泉": "龙泉驿区", "大面": "龙泉驿区", "书房": "龙泉驿区", "航天": "龙泉驿区",
    "十陵": "龙泉驿区", "西河": "龙泉驿区", "柏合": "龙泉驿区", "同安": "龙泉驿区",
    "新都": "新都区", "大丰": "新都区", "斑竹园": "新都区", "三河场": "新都区",
    "新繁": "新都区", "大件路": "新都区", "保利": "新都区", "毗河": "新都区",
    "青白江": "青白江区", "大弯": "青白江区", "凤凰湖": "青白江区", "城厢": "青白江区",
    "五津": "新津区", "花桥": "新津区", "普兴": "新津区", "花源": "新津区",
    "华严": "青白江区",
}

SEEN = set()          # 全局去重：detail_url 唯一标识一套房源
CRAWL_DATE = ''       # 本次采集日期（main 设置）
BATCH_TAG = ''        # 本次采集期次（main 设置）
TOTAL = 0


def log(*a):
    print("[crawl]", *a, flush=True)


def upgrade_image(url):
    if not url:
        return ""
    return re.sub(r"\.\d+x\d+\.jpg$", ".750x0.jpg", url)


def parse_follow_counts(text):
    """从 follow_info 文本解析关注人数与带看次数。链家列表页常见格式：
       '19人关注 / 近7天带看2次 / 2个月以前发布'。
    返回 {'favorite_count': int, 'view_count': int}，缺失时为 0。"""
    t = (text or "").replace(",", "").replace("，", "")
    fav = 0
    view = 0
    m = re.search(r"(\d+)\s*人关注", t)
    if m:
        fav = int(m.group(1))
    # 链家列表页没有浏览量，'带看'次数可视为看房热度参考
    m2 = re.search(r"近?\d*天?带看\s*(\d+)\s*次", t)
    if m2:
        view = int(m2.group(1))
    return {"favorite_count": fav, "view_count": view}


def parse_date(text, today):
    if not text:
        return today.strftime("%Y-%m-%d")
    t = text.replace("发布", "").strip()
    try:
        if "天以前" in t:
            n = int("".join(ch for ch in t if ch.isdigit()) or 0)
            return (today - dt.timedelta(days=n)).strftime("%Y-%m-%d")
        if "个月以前" in t:
            n = int("".join(ch for ch in t if ch.isdigit()) or 0)
            return (today - dt.timedelta(days=n * 30)).strftime("%Y-%m-%d")
        if "年以" in t:
            n = int("".join(ch for ch in t if ch.isdigit()) or 0)
            return (today - dt.timedelta(days=n * 365)).strftime("%Y-%m-%d")
        if "今天" in t:
            return today.strftime("%Y-%m-%d")
        if "昨天" in t:
            return (today - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    except Exception:
        pass
    return today.strftime("%Y-%m-%d")


def district_of(biz):
    if not biz:
        return "未知"
    for k, v in BIZ_DISTRICT.items():
        if k in biz:
            return v
    # 未命中映射时，直接以真实商圈名作为区域标签（保证跨区域图表/筛选一致）
    return biz


def is_blocked(page):
    if "captcha" in page.url or "hip.lianjia" in page.url or "login" in page.url or "clogin" in page.url:
        return True
    try:
        b = page.inner_text("body") or ""
        if "验证" in b and "机器人" in b:
            return True
    except Exception:
        pass
    return False


JS_EXTRACT = """
() => {
  const cards = [...document.querySelectorAll('ul.sellListContent > li')];
  return cards.map(li => {
    const a = li.querySelector('div.title a');
    const img = li.querySelector('img.lj-lazy');
    const hiA = li.querySelector('div.houseInfo a');
    const houseInfo = li.querySelector('div.houseInfo');
    const pos = li.querySelector('div.positionInfo');
    const total = li.querySelector('div.totalPrice span');
    const unit = li.querySelector('div.unitPrice span');
    const follow = li.querySelector('div.followInfo');
    return {
      title: a ? a.textContent.trim() : '',
      detail_url: a ? a.href : '',
      image_url: img ? (img.getAttribute('data-original') || img.getAttribute('src') || '') : '',
      community_a: hiA ? hiA.textContent.trim() : '',
      house_info: houseInfo ? houseInfo.textContent : '',
      position_info: pos ? pos.textContent : '',
      total_price: total ? total.textContent.trim() : '',
      unit_price: unit ? unit.textContent.trim() : '',
      follow_info: follow ? follow.textContent : '',
    };
  });
}
"""


def extract_cards(page, city, today):
    try:
        page.wait_for_selector("ul.sellListContent > li", timeout=12000)
    except Exception:
        return []
    try:
        rows = page.evaluate(JS_EXTRACT)
    except Exception as e:
        log(f"  JS抽取失败: {e}")
        return []
    recs = []
    for r in rows:
        try:
            # ---- 小区名：优先 houseInfo 里的 <a>，否则从 positionInfo("小区名 - 商圈") 取前半段 ----
            community_a = (r.get("community_a") or "").strip()
            pos = (r.get("position_info") or "").strip()
            if pos and "-" in pos:
                community_pos = pos.split("-")[0].strip()
                biz_circle = pos.split("-")[-1].strip()
            elif pos:
                community_pos = pos.strip()
                biz_circle = pos.strip()
            else:
                community_pos = ""
                biz_circle = "未知商圈"
            community = community_a if community_a else community_pos
            if not community:
                community = "未知小区"

            hi = (r.get("house_info") or "").replace("\n", " ").strip()
            if community and hi.startswith(community):
                hi = hi[len(community):].strip(" |")
            parts = [p.strip() for p in hi.split("|")]
            layout = parts[0] if len(parts) > 0 else ""
            area = parts[1].replace("平米", "").strip() if len(parts) > 1 else ""
            orientation = parts[2].strip() if len(parts) > 2 else ""
            floor = parts[4].strip() if len(parts) > 4 else ""
            total = (r.get("total_price") or "").strip()
            unit = (r.get("unit_price") or "").strip()
            follow = r.get("follow_info") or ""
            listing_date = parse_date(follow, today)
            counts = parse_follow_counts(follow)
            key = r.get("detail_url") or f"{community}|{layout}|{area}|{total}"
            if key in SEEN:
                continue
            SEEN.add(key)
            recs.append({
                "community": community, "district": district_of(biz_circle),
                "biz_circle": biz_circle, "layout": layout, "area": area,
                "orientation": orientation, "floor": floor,
                "total_price": total, "unit_price": unit,
                "listing_date": listing_date, "city": city, "source": "lianjia",
                "title": (r.get("title") or "").strip(),
                "image_url": upgrade_image(r.get("image_url") or ""),
                "detail_url": (r.get("detail_url") or "").strip(),
                "favorite_count": counts["favorite_count"],
                "view_count": counts["view_count"],
                "crawl_date": CRAWL_DATE,
                "batch": BATCH_TAG,
                "source_platform": "lianjia",
                "build_year": "",
                "date_source": "estimated",
            })
        except Exception as e:
            log(f"  卡片解析跳过: {e}")
            continue
    return recs


def build_url(base, mode):
    kind, val = mode
    if kind == "sort":
        return base + "pg1/" if val == "default" else base + "pg1/?sort=" + val
    else:  # room filter
        return base + "pg1/?beds=" + val


def _run_modes(page, city_cn, slug, today, city_recs, base, modes, max_per_city):
    """顺序抓取一组模式(sort 或 room)。连续 3 次 +0 提前跳出，避免反爬返回的重复页浪费时间。"""
    consec_zero = 0
    for kind, val in modes:
        if len(city_recs) >= max_per_city:
            break
        url = build_url(base, (kind, val))
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1100 + (hash(kind + val + slug) % 700))
            if is_blocked(page):
                log(f"  [{city_cn}] {kind}={val} 触发风控，停止该城市采集")
                break
            recs = extract_cards(page, city_cn, today)
            city_recs.extend(recs)
            d = len(recs)
            log(f"  [{city_cn}] {kind}={val:9s} +{d} (城市累计 {len(city_recs)})")
            consec_zero = consec_zero + 1 if d == 0 else 0
            if consec_zero >= 3:
                log(f"  [{city_cn}] 连续 3 次无新增，提前结束本组")
                break
        except Exception as e:
            log(f"  [{city_cn}] {kind}={val} 异常: {e}")
        time.sleep(0.7 + (hash(kind + val + slug) % 1.5))


def crawl_city(page, city_cn, slug, today, out_dir, max_per_city=2000):
    base = f"https://{slug}.lianjia.com/ershoufang/"
    city_recs = []
    # 先跑排序组；再独立跑户型组(户型筛选与排序正交，常能补到新房源)
    _run_modes(page, city_cn, slug, today, city_recs, base, [("sort", s) for s in SORTS], max_per_city)
    _run_modes(page, city_cn, slug, today, city_recs, base, [("room", r) for r in ROOMS], max_per_city)
    # 按城市落盘
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "raw.json"
    with open(out_file, "w", encoding="utf-8") as f:
        for r in city_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log(f"[{city_cn}] 完成 {len(city_recs)} 条 -> {out_file}")
    return len(city_recs)


def main():
    global TOTAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities", default="", help="逗号分隔的城市中文名，如 成都,北京,上海；留空用默认清单")
    ap.add_argument("--headless", action="store_true", default=True)
    ap.add_argument("--batch", default="", help="采集期次标签，如 2026-12-P1")
    ap.add_argument("--out-root", default="", help="输出根目录")
    ap.add_argument("--max-total", type=int, default=50000, help="全局新增上限")
    args = ap.parse_args()

    if args.cities.strip():
        wanted = [c.strip() for c in args.cities.split(",") if c.strip()]
        cities = {c: DEFAULT_CITIES[c] for c in wanted if c in DEFAULT_CITIES}
        if not cities:
            print("无匹配城市，退出")
            return
    else:
        cities = DEFAULT_CITIES

    today = dt.date.today()
    date_str = today.strftime("%Y-%m-%d")
    global CRAWL_DATE, BATCH_TAG
    batch = args.batch.strip() or ("P1-" + date_str)
    CRAWL_DATE, BATCH_TAG = date_str, batch
    root = Path(args.out_root) if args.out_root.strip() else (Path.home() / "housing-data" / "raw")
    # 载入历史批次 URL，实现跨期去重（不重复请求已采房源）
    for _pat in ("*/*/raw.json", "*/*/*.jsonl", "*/*/*/*.jsonl", "*/*/*/*.json"):
        for _f in root.glob(_pat):
            if "_combined" in str(_f):
                continue
            try:
                for _line in _f.open(encoding="utf-8"):
                    _line = _line.strip()
                    if not _line:
                        continue
                    _u = json.loads(_line).get("detail_url")
                    if _u:
                        SEEN.add(_u)
            except Exception:
                pass
    print("[crawl] 历史 URL %d 条，本期批次 %s" % (len(SEEN), batch))

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=args.headless,
            args=["--disable-blink-features=AutomationControlled",
                  "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        context = browser.new_context(
            user_agent=UA, viewport={"width": 1440, "height": 900},
            locale="zh-CN", accept_downloads=False,
        )
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
        page = context.new_page()
        page.set_default_timeout(8000)

        # 先访问成都首页建立会话/cookie
        log("访问成都首页建立会话 ...")
        try:
            page.goto("https://cd.lianjia.com/ershoufang/pg1/", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)
        except Exception as e:
            log(f"  首页访问异常: {e}")

        for city_cn, slug in cities.items():
            if TOTAL >= args.max_total:
                log("已达总量上限 %d，停止" % args.max_total)
                break
            out_dir = root / city_cn / date_str / batch
            log(f"==== 开始城市 {city_cn}({slug}) ====")
            try:
                n = crawl_city(page, city_cn, slug, today, out_dir)
                TOTAL += n
            except Exception as e:
                log(f"  [{city_cn}] 城市采集异常: {e}")
            time.sleep(2)
        browser.close()

    log(f"全部完成: 累计 {TOTAL} 条真实房源，覆盖 {len(cities)} 个城市")


if __name__ == "__main__":
    main()
