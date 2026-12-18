"""把 HowToCook（https://github.com/Anduin2017/HowToCook）的 Markdown 菜谱解析成本地 JSON 菜谱库。

用法：
    python build_recipes.py <HowToCook 仓库目录>
默认输出到 backend/data/recipes.json。
"""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "data" / "recipes.json"

CATEGORY_MAP = {
    "meat_dish": "荤菜",
    "aquatic": "荤菜",
    "vegetable_dish": "素菜",
    "soup": "汤类",
    "staple": "主食",
}

EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u20E3\u2B00-\u2BFF\u2300-\u23FF]+")

UNITS = [
    "千克", "公斤", "毫升", "汤匙", "茶匙", "小勺", "大勺",
    "个", "只", "颗", "枚", "根", "片", "瓣", "块", "把", "勺", "碗", "杯", "包", "袋",
    "罐", "盒", "条", "头", "朵", "棵", "粒", "支", "张", "滴", "撮", "份", "斤", "两",
    "克", "升", "g", "ml", "kg", "l", "L", "G", "ML",
]
UNIT_RE = re.compile("|".join(re.escape(u) for u in sorted(set(UNITS), key=len, reverse=True)), re.I)

TOOL_WORDS = (
    "锅", "碗", "盘", "刀", "砧板", "菜板", "铲", "漏勺", "模具", "搅拌", "烤箱", "微波炉",
    "电饭煲", "空气炸锅", "破壁机", "料理机", "粉碎机", "量杯", "厨房秤", "保鲜膜", "锡纸", "油纸",
    "擀面杖", "筛", "打蛋器", "容器", "工具", "筷子", "牙签", "棉线", "烤架", "温度计",
    "电饼铛", "蒸箱", "蒸锅", "高压锅", "平底锅", "炒锅", "砂锅", "汤锅", "布", "盆",
)
SKIP_WORDS = ("黑暗料理", "口味可选", "每份", "总量", "计划做", "正好够", "人食用", "人份")
SKIP_PREFIXES = ("作为", "根据", "原则", "注意", "注：", "注:", "可选", "提示")
TOOL_SUFFIX_RE = re.compile(r"(?:锅|碗|盘|容器|模具|工具|机|炉|箱|刀|板|铲|筛|勺|杯|盆|壶|具|器|布|膜|纸|夹|手套)$")

CN_DIGITS = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
NUM_RE = re.compile(r"(\d+)\s*/\s*(\d+)|(\d+(?:\.\d+)?)(?:\s*(?:[-~～—–−到至])\s*(\d+(?:\.\d+)?))?")
MUL_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[xX×*]\s*(\d+(?:\.\d+)?)\s*(?:=\s*(\d+(?:\.\d+)?)\s*)?")


def clean_text(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = EMOJI_RE.sub("", s)
    s = s.replace("**", "").replace("__", "").replace("`", "")
    s = re.sub(r"(?<![\w*])\*(?!\*)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def cn_to_num(text):
    if text == "半":
        return 0.5
    if "十" in text:
        left, _, right = text.partition("十")
        if left and left not in CN_DIGITS:
            return None
        if right and right not in CN_DIGITS:
            return None
        return (CN_DIGITS[left] if left else 1) * 10 + (CN_DIGITS[right] if right else 0)
    if len(text) == 1 and text in CN_DIGITS:
        return CN_DIGITS[text]
    return None


def clean_name(name):
    name = clean_text(name)
    name = re.sub(r"[（(\[【][^）)\]】]*[）)\]】]", "", name)
    name = re.sub(r"(的用量为|的用量|用量为|用量|需要)$", "", name)
    name = re.sub(r"[：:，,。.、=＝]+$", "", name).strip()
    return name


def normalize_unit(qty, unit):
    low = unit.lower()
    if unit in ("千克", "公斤") or low == "kg":
        return qty * 1000, "克"
    if unit == "斤":
        return qty * 500, "克"
    if unit == "两":
        return qty * 50, "克"
    if unit in ("克", "g", "G"):
        return qty, "克"
    if unit in ("毫升", "ml", "mL", "ML"):
        return qty, "毫升"
    if unit in ("升", "l", "L"):
        return qty * 1000, "毫升"
    return qty, unit


NON_QTY_RE = re.compile(r"^\s*(?:℃|°|%|％|度|分钟|秒|小时|cm|mm|厘米|毫米)")
CN_NUM_UNIT_RE = re.compile(r"([一二两三四五六七八九十半]+)\s*(" + UNIT_RE.pattern + ")", re.I)
LEAD_CN_RE = re.compile(r"^([一二两三四五六七八九十半]+)\s*(" + UNIT_RE.pattern + r")\s*(.+)$", re.I)


def match_qty(num):
    if num.group(1):
        return int(num.group(1)) / int(num.group(2))
    if num.group(4):
        return (float(num.group(3)) + float(num.group(4))) / 2
    return float(num.group(3))


def format_amount(qty, unit_match):
    unit = unit_match.group(0) if unit_match else ("份" if qty else "")
    qty = round(qty, 2)
    if qty == int(qty):
        qty = int(qty)
    return normalize_unit(qty, unit)


def amount_after_number(num, rest):
    rest = rest.lstrip()
    unit_match = UNIT_RE.match(rest)
    if not unit_match and NON_QTY_RE.match(rest):
        return None, ""
    return format_amount(match_qty(num), unit_match)


def parse_amount(text):
    """从用量描述里解析 (数量, 单位)，解析不出数量时返回 (None, 单位或空串)。"""
    t = clean_text(text)
    mul = MUL_RE.match(t)
    if mul:
        qty = float(mul.group(1)) * float(mul.group(2))
        return format_amount(qty, UNIT_RE.match(t[mul.end():].lstrip()))
    num = NUM_RE.search(t)
    if num:
        return amount_after_number(num, t[num.end():])
    cn = CN_NUM_UNIT_RE.search(t)
    if cn:
        qty = cn_to_num(cn.group(1))
        if qty is not None:
            return normalize_unit(qty, cn.group(2))
    return None, ""


def clean_line(raw):
    s = re.sub(r"^\s*(?:[-*+]|\d+[.、)])\s+", "", raw).replace("\\*", "*")
    s = clean_text(s)
    s = re.sub(r"份数\s*[*xX×]\s*", "", s)
    s = re.sub(r"[*xX×]\s*份数", "", s)
    s = re.sub(r"(?<!\S)份数(?!\S)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def valid_name(name):
    name = re.sub(r"^(约|大约)\s*", "", name).strip()
    return bool(name) and len(name) <= 14 and not re.search(r"[，,。；;]", name) and not name.startswith(SKIP_PREFIXES)


def make_item(name, qty, unit, raw):
    name = re.sub(r"^(约|大约)\s*", "", name).strip()
    if not valid_name(name):
        return None
    return {"name": name, "quantity": qty, "unit": unit, "raw": raw}


def parse_ingredient_line(raw):
    line = clean_line(raw)
    if not line or line.startswith("|") or re.fullmatch(r"[-—\s]+", line):
        return None
    if any(word in line for word in SKIP_WORDS):
        return None
    if line.startswith("（") or line.startswith("(") or line.endswith("：") or line.endswith(":"):
        return None

    # 「名称：用量」
    m = re.match(r"^([^：:]{1,40})[：:]\s*(.+)$", line)
    if m and not re.search(r"\d", m.group(1)):
        qty, unit = parse_amount(m.group(2))
        return make_item(clean_name(m.group(1)), qty, unit, line)

    # 「名称（用量）」或「名称（备注）」
    pm = re.match(r"^([^（(]{1,40})[（(]([^）)]*)[）)]\s*(.*)$", line)
    if pm:
        pname = clean_name(pm.group(1))
        inner = re.sub(r"^(约|大约|大概|适量|少许)\s*", "", pm.group(2).strip())
        if pname and not re.search(r"\d", pname) and re.match(r"^(?:\d|[一二两三四五六七八九十半])", inner):
            qty, unit = parse_amount(inner)
            if qty is not None:
                return make_item(pname, qty, unit, line)
        # 括号里只是温度、可选等备注，去掉括号后按普通写法继续
        line = re.sub(r"\s+", " ", re.sub(r"[（(][^）)]*[）)]", " ", line)).strip()
        if not line:
            return None

    # 「125ml 淡奶油」「1 个茄子」用量写在名称前
    lead = NUM_RE.match(line)
    if lead:
        rest = line[lead.end():].lstrip()
        unit_match = UNIT_RE.match(rest)
        if unit_match:
            name = clean_name(rest[unit_match.end():])
            if valid_name(name):
                qty, unit = format_amount(match_qty(lead), unit_match)
                return make_item(name, qty, unit, line)
    cn_lead = LEAD_CN_RE.match(line)
    if cn_lead:
        qty = cn_to_num(cn_lead.group(1))
        name = clean_name(cn_lead.group(3))
        if qty is not None and valid_name(name):
            return make_item(name, *normalize_unit(qty, cn_lead.group(2)), line)

    # 「猪肉 200g」
    num = NUM_RE.search(line)
    prefix = line[:num.start()] if num else ""
    if num and prefix.count("(") + prefix.count("（") == prefix.count(")") + prefix.count("）"):
        qty, unit = amount_after_number(num, line[num.end():])
        return make_item(clean_name(prefix), qty, unit, line)

    # 「大蒜 两瓣」
    cn = CN_NUM_UNIT_RE.search(line)
    if cn and cn.start() > 0:
        qty = cn_to_num(cn.group(1))
        if qty is not None:
            return make_item(clean_name(line[:cn.start()]), *normalize_unit(qty, cn.group(2)), line)

    # 只有名称，没有用量
    name = clean_name(re.sub(r"^(约|大约|大概|适量|少许)\s*", "", line))
    return make_item(name, None, "", line)


def parse_bullets(lines):
    items, seen = [], set()
    for line in lines:
        item = parse_ingredient_line(line)
        if not item or item["name"] in seen:
            continue
        seen.add(item["name"])
        items.append(item)
    return items


def parse_tables(lines):
    items, seen = [], set()
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        if cells[0] in ("原料", "食材", "材料", "名称"):
            continue
        name = clean_name(cells[0])
        if not name or name in seen:
            continue
        qty, unit = parse_amount(cells[1])
        seen.add(name)
        items.append({"name": name, "quantity": qty, "unit": unit, "raw": f"{name} {clean_text(cells[1])}"})
    return items


def split_sections(text):
    """返回 (标题, {二级标题: 内容行列表}, 标题前正文行)。"""
    lines = text.splitlines()
    title, intro, sections, current = None, [], {}, None
    for line in lines:
        h1 = re.match(r"^#\s+(.+?)\s*$", line)
        if h1 and title is None:
            title = clean_text(h1.group(1))
            continue
        h2 = re.match(r"^##\s+(.+?)\s*$", line)
        if h2:
            current = clean_text(h2.group(1))
            sections.setdefault(current, [])
            continue
        if current is None:
            intro.append(line)
        else:
            sections[current].append(line)
    return title, intro, sections


def find_section(sections, *keywords):
    """按关键词优先级找章节：先找「计算」，找不到再退回其他章节。"""
    for kw in keywords:
        for key, lines in sections.items():
            if kw in key:
                return lines
    return []


def parse_ingredients(sections):
    calc = find_section(sections, "计算", "原料", "用量", "配料")
    bullet_lines = [l for l in calc if re.match(r"^\s*[-*+]\s+", l)]
    items = parse_bullets(bullet_lines)
    if not items:
        items = parse_tables(calc)
    if not items:
        # 部分菜谱把用量写在「必备原料和工具」里
        raw_lines = find_section(sections, "必备原料", "原料", "材料")
        bullet_lines = [l for l in raw_lines if re.match(r"^\s*[-*+]\s+", l)]
        items = parse_bullets(bullet_lines)
    return [
        it for it in items
        if not TOOL_SUFFIX_RE.search(it["name"])
        and not (it["quantity"] is None and any(w in it["name"] for w in TOOL_WORDS))
    ]


def parse_steps(sections):
    lines = find_section(sections, "操作", "步骤", "做法")
    steps, fallback = [], []
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("<!--") or re.fullmatch(r"[-—\s]+", stripped):
            continue
        if re.match(r"^#{3,}\s", stripped):
            continue
        text = clean_text(stripped)
        if not text or text.startswith("如果您遵循本指南"):
            continue
        indented = raw[:1] in (" ", "\t") and bool(re.match(r"^\s+(?:[-*+]|\d+[.、)])", raw))
        item = re.match(r"^\s*(?:\d+[.、)]|[-*+]\s)\s*(.+)$", stripped)
        if item:
            content = clean_text(item.group(1))
            if not content:
                continue
            if indented and steps:
                steps[-1] += "；" + content
            else:
                steps.append(content)
        else:
            fallback.append(text)
            if steps and not re.match(r"^\s*(?:[-*+]\s|\d+[.、)])", raw):
                continue
    if not steps:
        steps = fallback
    return steps[:60]


def parse_description(intro, title, name):
    parts = []
    for line in intro:
        text = clean_text(line)
        if not text or text.startswith("预估") or text.startswith("如果您遵循"):
            continue
        if line.strip().startswith("---") or line.strip().startswith("!["):
            continue
        parts.append(text)
    desc = " ".join(parts).strip()
    if len(desc) > 180:
        desc = desc[:178].rstrip() + "…"
    return desc


def parse_file(path, source_root):
    text = path.read_text(encoding="utf-8")
    title, intro, sections = split_sections(text)
    name = path.stem if path.stem else (title or "").replace("的做法", "")
    if not name:
        return None
    rel = path.relative_to(source_root).as_posix()
    top = path.relative_to(source_root / "dishes").parts[0]
    body = text
    difficulty = re.search(r"预估烹饪难度[：:]\s*([★☆]+)", body)
    calories = re.search(r"预估卡路里[：:]\s*(\d+)", body)
    ingredients = parse_ingredients(sections)
    steps = parse_steps(sections)
    return {
        "name": name,
        "category": CATEGORY_MAP.get(top, "其他"),
        "description": parse_description(intro, title, name),
        "difficulty": difficulty.group(1).count("★") if difficulty else None,
        "calories": int(calories.group(1)) if calories else None,
        "ingredients": ingredients,
        "steps": steps,
        "source": "HowToCook",
        "source_path": rel,
    }


def main():
    parser = argparse.ArgumentParser(description="解析 HowToCook 菜谱为本地 JSON 菜谱库")
    parser.add_argument("source", help="HowToCook 仓库目录（包含 dishes/ 子目录）")
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUT), help="输出 JSON 路径")
    args = parser.parse_args()

    root = Path(args.source).resolve()
    dish_dir = root / "dishes"
    if not dish_dir.is_dir():
        raise SystemExit(f"未找到 {dish_dir}，请确认传入的是 HowToCook 仓库根目录")

    recipes, skipped = [], []
    for path in sorted(dish_dir.rglob("*.md")):
        rel_parts = path.relative_to(dish_dir).parts
        if "template" in rel_parts or path.stem == "示例菜":
            continue
        try:
            recipe = parse_file(path, root)
        except Exception as exc:  # 单篇解析失败不影响整体
            skipped.append((path.as_posix(), str(exc)))
            continue
        if recipe and recipe["name"]:
            recipes.append(recipe)

    recipes.sort(key=lambda r: (r["source_path"], r["name"]))
    for idx, recipe in enumerate(recipes, 1):
        recipe["id"] = idx

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(recipes, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    no_ing = sum(1 for r in recipes if not r["ingredients"])
    no_step = sum(1 for r in recipes if not r["steps"])
    with_qty = sum(1 for r in recipes for i in r["ingredients"] if i["quantity"] is not None)
    total_ing = sum(len(r["ingredients"]) for r in recipes)
    print(f"解析完成：{len(recipes)} 道菜谱 -> {out}")
    print(f"食材 {total_ing} 条（其中 {with_qty} 条带用量），无食材 {no_ing} 道，无步骤 {no_step} 道，失败 {len(skipped)} 篇")
    for path, err in skipped:
        print("  跳过", path, err)


if __name__ == "__main__":
    main()
