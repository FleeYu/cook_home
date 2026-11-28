"""下载 Fluent Emoji 3D 贴纸到 frontend/public/emoji/（本地托管，离线可用）。
用法：python download_emoji.py
来源：https://github.com/microsoft/fluentui-emoji （MIT 协议）
已存在的文件会跳过；新增贴纸时在 ASSETS 里加一行再跑一次即可。
"""
import os
import urllib.parse
import urllib.request

DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "public", "emoji")

# 本地文件名 -> 仓库内相对路径
ASSETS = {
    # —— 页面映射在用的 ——
    "cut_of_meat_3d.png": "Cut of meat/3D/cut_of_meat_3d.png",
    "potato_3d.png": "Potato/3D/potato_3d.png",
    "egg_3d.png": "Egg/3D/egg_3d.png",
    "poultry_leg_3d.png": "Poultry leg/3D/poultry_leg_3d.png",
    "leafy_green_3d.png": "Leafy green/3D/leafy_green_3d.png",
    "ginger_root_3d.png": "Ginger root/3D/ginger_root_3d.png",
    "bell_pepper_3d.png": "Bell pepper/3D/bell_pepper_3d.png",
    "garlic_3d.png": "Garlic/3D/garlic_3d.png",
    "cooked_rice_3d.png": "Cooked rice/3D/cooked_rice_3d.png",
    "butter_3d.png": "Butter/3D/butter_3d.png",
    "carrot_3d.png": "Carrot/3D/carrot_3d.png",
    "fish_3d.png": "Fish/3D/fish_3d.png",
    "shrimp_3d.png": "Shrimp/3D/shrimp_3d.png",
    "crab_3d.png": "Crab/3D/crab_3d.png",
    "mushroom_3d.png": "Mushroom/3D/mushroom_3d.png",
    "herb_3d.png": "Herb/3D/herb_3d.png",
    "basket_3d.png": "Basket/3D/basket_3d.png",
    "cucumber_3d.png": "Cucumber/3D/cucumber_3d.png",
    "eggplant_3d.png": "Eggplant/3D/eggplant_3d.png",
    "bread_3d.png": "Bread/3D/bread_3d.png",
    "salt_3d.png": "Salt/3D/salt_3d.png",
    "banana_3d.png": "Banana/3D/banana_3d.png",
    "grapes_3d.png": "Grapes/3D/grapes_3d.png",
    "strawberry_3d.png": "Strawberry/3D/strawberry_3d.png",
    "watermelon_3d.png": "Watermelon/3D/watermelon_3d.png",
    "tangerine_3d.png": "Tangerine/3D/tangerine_3d.png",
    "red_apple_3d.png": "Red apple/3D/red_apple_3d.png",
    "glass_of_milk_3d.png": "Glass of milk/3D/glass_of_milk_3d.png",
    "ear_of_corn_3d.png": "Ear of corn/3D/ear_of_corn_3d.png",
    "chili_pepper_3d.png": "Chili pepper/3D/chili_pepper_3d.png",
    "jack_o_lantern_3d.png": "Jack-o-lantern/3D/jack-o-lantern_3d.png",
    "steaming_bowl_3d.png": "Steaming bowl/3D/steaming_bowl_3d.png",
    "roasted_sweet_potato_3d.png": "Roasted sweet potato/3D/roasted_sweet_potato_3d.png",
    # —— 常见食材扩展（以后加菜直接可用） ——
    "tomato_3d.png": "Tomato/3D/tomato_3d.png",
    "onion_3d.png": "Onion/3D/onion_3d.png",
    "broccoli_3d.png": "Broccoli/3D/broccoli_3d.png",
    "chestnut_3d.png": "Chestnut/3D/chestnut_3d.png",
    "honey_pot_3d.png": "Honey pot/3D/honey_pot_3d.png",
    "peanuts_3d.png": "Peanuts/3D/peanuts_3d.png",
    "cheese_3d.png": "Cheese/3D/cheese_3d.png",
    "bacon_3d.png": "Bacon/3D/bacon_3d.png",
    "fried_shrimp_3d.png": "Fried shrimp/3D/fried_shrimp_3d.png",
    "squid_3d.png": "Squid/3D/squid_3d.png",
    "dumpling_3d.png": "Dumpling/3D/dumpling_3d.png",
    "curry_rice_3d.png": "Curry rice/3D/curry_rice_3d.png",
    "bowl_with_spoon_3d.png": "Bowl with spoon/3D/bowl_with_spoon_3d.png",
    "rice_ball_3d.png": "Rice ball/3D/rice_ball_3d.png",
    "rice_cracker_3d.png": "Rice cracker/3D/rice_cracker_3d.png",
    "bento_box_3d.png": "Bento box/3D/bento_box_3d.png",
    "pot_of_food_3d.png": "Pot of food/3D/pot_of_food_3d.png",
    "green_salad_3d.png": "Green salad/3D/green_salad_3d.png",
    "cooking_3d.png": "Cooking/3D/cooking_3d.png",
    "flatbread_3d.png": "Flatbread/3D/flatbread_3d.png",
    "bagel_bread_3d.png": "Bagel bread/3D/bagel_bread_3d.png",
    "croissant_3d.png": "Croissant/3D/croissant_3d.png",
    "sandwich_3d.png": "Sandwich/3D/sandwich_3d.png",
    "french_fries_3d.png": "French fries/3D/french_fries_3d.png",
    "pizza_3d.png": "Pizza/3D/pizza_3d.png",
    "hot_dog_3d.png": "Hot dog/3D/hot_dog_3d.png",
    "dango_3d.png": "Dango/3D/dango_3d.png",
    "teacup_without_handle_3d.png": "Teacup without handle/3D/teacup_without_handle_3d.png",
    "bubble_tea_3d.png": "Bubble tea/3D/bubble_tea_3d.png",
    "cup_with_straw_3d.png": "Cup with straw/3D/cup_with_straw_3d.png",
    "olive_3d.png": "Olive/3D/olive_3d.png",
    "bone_3d.png": "Bone/3D/bone_3d.png",
    "duck_3d.png": "Duck/3D/duck_3d.png",
    "chicken_3d.png": "Chicken/3D/chicken_3d.png",
    "lobster_3d.png": "Lobster/3D/lobster_3d.png",
    "peach_3d.png": "Peach/3D/peach_3d.png",
    "pineapple_3d.png": "Pineapple/3D/pineapple_3d.png",
    "mango_3d.png": "Mango/3D/mango_3d.png",
    "lemon_3d.png": "Lemon/3D/lemon_3d.png",
    "cherries_3d.png": "Cherries/3D/cherries_3d.png",
    "coconut_3d.png": "Coconut/3D/coconut_3d.png",
    "pear_3d.png": "Pear/3D/pear_3d.png",
    "kiwi_fruit_3d.png": "Kiwi fruit/3D/kiwi_fruit_3d.png",
    "hot_pepper_3d.png": "Hot pepper/3D/hot_pepper_3d.png",
}

SOURCES = [
    "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/",
    "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/",
]


def fetch(rel_path, dest):
    quoted = urllib.parse.quote(rel_path)
    for base in SOURCES:
        try:
            with urllib.request.urlopen(base + quoted, timeout=25) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            return True
        except Exception:
            continue
    return False


def main():
    os.makedirs(DEST, exist_ok=True)
    ok = skip = 0
    failed = []
    for fname, rel in ASSETS.items():
        dest = os.path.join(DEST, fname)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            skip += 1
            continue
        if fetch(rel, dest):
            ok += 1
        else:
            failed.append(fname)
    print(f"贴纸就绪：新下载 {ok} 个，已有 {skip} 个，共 {len(ASSETS)} 个")
    if failed:
        print("下载失败（将走 Twemoji 备选）：")
        for f in failed:
            print("  -", f)


if __name__ == "__main__":
    main()
