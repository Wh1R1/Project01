#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
采样数据生成器（设计文档 2.1 / 风险应对"备用方案"）
------------------------------------------------------------------
- 产出符合清洗口径的"原始房源"JSON，落盘到 ~/housing-data/raw/<city>/<date>/raw.json
  （代表 HDFS /housing/raw/<city>/<date>/*，供 Spark 清洗作业读取）
- 同时故意混入少量脏数据（缺 district / 缺价格 / 离群单价），用于验证清洗规则 2.4
- 不依赖外网，保证"采集→HDFS→Spark→MySQL→API→前端"全链路在本地可跑通
- 真实 Scrapy 爬虫抓取成功后，可替换本步骤（输出同一 JSON 结构即可）
"""
import json
import os
import random
from datetime import date, timedelta

CITY = "成都"
BATCH = date.today().strftime("%Y-%m-%d")

# 行政区 -> 商圈 -> 小区（模拟真实结构）
DISTRICTS = {
    "高新区": ["金融城", "大源", "中和", "新川"],
    "锦江区": ["春熙路", "攀成钢", "三圣乡", "东大街"],
    "武侯区": ["桐梓林", "双楠", "神仙树", "簇桥"],
    "青羊区": ["宽窄巷子", "金沙", "光华", "草市街"],
    "金牛区": ["交大", "五块石", "茶店子", "营门口"],
    "成华区": ["建设路", "万象城", "驷马桥", "龙潭"],
    "天府新区": ["华阳", "麓山", "万安", "兴隆湖"],
}

COMMUNITIES = {
    "金融城": ["中海城南一号", "誉峰", "棕榈泉国际中心"],
    "大源": ["华润凤凰城", "中海兰庭", "凯德世纪名邸"],
    "中和": ["名著司南", "香榭国际", "领馆国际城"],
    "新川": ["融创香璟台", "龙湖九里晴川", "北大资源燕楠国际"],
    "春熙路": ["IFS国金中心", "王府井公寓", "时代豪庭"],
    "攀成钢": ["乐天圣苑", "通用时代国际", "绿地锦天府"],
    "三圣乡": ["卓锦城", "华都美林湾", "蓝光锦江里"],
    "东大街": ["镏金岁月", "蓝光时代华章", "合能耀之城"],
    "桐梓林": ["桐梓林壹号", "首座", "中华园"],
    "双楠": ["双楠映象", "置信丽都", "碧云天"],
    "神仙树": ["神仙树大院", "中海名城", "长城半岛"],
    "簇桥": ["保利花园", "蓝光金双楠", "中铁瑞城"],
    "宽窄巷子": ["宽景", "同仁路", "金河苑"],
    "金沙": ["金沙鹭岛", "仁和金沙", "中大君悦金沙"],
    "光华": ["光华锦苑", "香槟光华", "恒大翡翠华庭"],
    "草市街": ["草市街小区", "北东街", "正通顺街"],
    "交大": ["交大智能小区", "九里堤小区", "香木林"],
    "五块石": ["五块石小区", "玉局庵", "福宁路"],
    "茶店子": ["茶店子小区", "育苗路", "金府路"],
    "营门口": ["营门口小区", "银沙路", "为民路"],
    "建设路": ["建设路小区", "SM广场", "万科金域蓝湾"],
    "万象城": ["华润二十四城", "万象城公寓", "双庆路"],
    "驷马桥": ["驷马桥小区", "红花北路", "高笋塘"],
    "龙潭": ["龙潭小区", "成康路", "华冠路"],
    "华阳": ["华阳小区", "滨河花园", "府河音乐花园"],
    "麓山": ["麓山国际", "恒大名都", "锦标城"],
    "万安": ["万安小区", "雅居乐", "碧桂园海昌"],
    "兴隆湖": ["兴隆湖小区", "天投", "蓉江湖畔"],
}

LAYOUTS = ["1室1厅", "2室1厅", "2室2厅", "3室1厅", "3室2厅", "4室2厅", "5室2厅"]
ORIENTATIONS = ["朝南", "朝北", "朝东", "朝西", "南北通透"]
FLOOR_LEVELS = ["低楼层", "中楼层", "高楼层"]


def gen_one(i):
    district = random.choice(list(DISTRICTS.keys()))
    biz = random.choice(DISTRICTS[district])
    community = random.choice(COMMUNITIES.get(biz, ["未知小区"]))
    layout = random.choice(LAYOUTS)
    # 面积与户型相关
    rooms = int(layout[0])
    area = round(random.uniform(40 + rooms * 12, 60 + rooms * 25), 1)
    # 单价受区域影响（金融城等核心区更贵）
    base = {"高新区": 26000, "锦江区": 24000, "武侯区": 21000, "青羊区": 20000,
            "金牛区": 16000, "成华区": 17000, "天府新区": 19000}.get(district, 18000)
    unit_price = int(base * random.uniform(0.8, 1.25))
    total_price = round(area * unit_price / 10000.0, 1)  # 万元
    floor_level = random.choice(FLOOR_LEVELS)
    total_floor = random.choice([6, 11, 18, 26, 33])
    floor = f"{floor_level}/共{total_floor}层"
    # 挂牌日期：近 8 个月内
    listing_date = (date.today() - timedelta(days=random.randint(0, 240))).strftime("%Y-%m-%d")
    return {
        "community": community,
        "district": district,
        "biz_circle": biz,
        "layout": layout,
        "area": area,                       # 数值型（真实爬虫会带"平米"文本，清洗会统一）
        "orientation": random.choice(ORIENTATIONS),
        "floor": floor,
        "total_price": total_price,         # 万元
        "unit_price": unit_price,           # 元/㎡
        "listing_date": listing_date,
        "city": CITY,
        "source": "链家",
    }


def main():
    random.seed(20260908)
    n = 12000
    rows = []
    for i in range(n):
        rows.append(gen_one(i))

    # 注入脏数据（验证清洗规则）
    dirty = [
        # 缺 district
        {"community": "X小区", "district": "", "biz_circle": "未知", "layout": "3室2厅",
         "area": 89.5, "orientation": "朝南", "floor": "中楼层/共18层",
         "total_price": 235, "unit_price": 26257, "listing_date": "2026-05-01", "city": CITY, "source": "链家"},
        # 缺 total_price
        {"community": "Y小区", "district": "高新区", "biz_circle": "金融城", "layout": "2室2厅",
         "area": 78.0, "orientation": "朝南", "floor": "高楼层/共26层",
         "total_price": None, "unit_price": 28000, "listing_date": "2026-04-12", "city": CITY, "source": "链家"},
        # 离群单价（远高于正常）
        {"community": "Z小区", "district": "锦江区", "biz_circle": "攀成钢", "layout": "4室2厅",
         "area": 200.0, "orientation": "南北通透", "floor": "低楼层/共6层",
         "total_price": 99999, "unit_price": 500000, "listing_date": "2026-03-20", "city": CITY, "source": "链家"},
        # 面积过小离群
        {"community": "W小区", "district": "武侯区", "biz_circle": "双楠", "layout": "1室1厅",
         "area": 3.0, "orientation": "朝北", "floor": "中楼层/共11层",
         "total_price": 30, "unit_price": 100000, "listing_date": "2026-02-15", "city": CITY, "source": "链家"},
    ]
    rows.extend(dirty)

    out_dir = os.path.expanduser(f"~/housing-data/raw/{CITY}/{BATCH}")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "raw.json")
    # 写 JSON Lines（每行一个 JSON 对象），兼容 Spark read.json 与 Scrapy 输出
    with open(out_file, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"生成原始数据 {len(rows)} 条(降抛JSONL) -> {out_file}")


if __name__ == "__main__":
    main()
