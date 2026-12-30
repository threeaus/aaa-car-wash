"""每辆车、每种颜色各有一位车主：车里落下的东西跟着人走。颜色 0 沿用手工摆放（props_place_*.json），这里是其余九位。
条目：(道具, 站点, 预转欧拉°[, 参数])；参数 yaw=固定偏航 lim=允许倾角 h=色相偏移(0–1) s=饱和 v=明度 z=(最低,最高)落点高度"""
LIE = (90, 0, 0)
R = {
 'sedan': {
  1: [  # 酒红：爱逛街的女主人
   ('sunglasses', 'seat', 0), ('high_heel', 'foot', 0), ('perfume', 'wheel', 0), ('lipstick', 'console', 0), ('gum', 'console', 0),
   ('tissue', 'pdash', 0), ('shopping_bag', 'pseat', 0), ('tickets', 'pdoor', 0), ('high_heel', 'backR', 0, dict(h=.55, s=.5, v=.5)),
   ('headphones', 'rearR', 0, dict(h=.95)), ('milktea', 'rearL', LIE), ('lipstick', 'backC', 0, dict(h=.92)), ('sunglasses', 'footR', 0),
   ('shoebox', 'trunkL', 0, dict(h=.62, s=.6)), ('umbrella', 'trunkL', 0, dict(h=.35)), ('shopping_bag', 'trunkR', 0), ('high_heel', 'trunkR', 0)],
  2: [  # 墨绿：带孙辈的老先生
   ('beads', 'seat', 0), ('tissue', 'foot', 0), ('crayons', 'wheel', 0), ('tea_tin', 'console', 0), ('lunchbox', 'pseat', 0),
   ('cookie_box', 'pdash', 0), ('teddy', 'rearR', 0), ('blanket', 'rearL', 0), ('kid_shoes', 'footR', 0), ('straw_bottle', 'backC', LIE),
   ('crayons', 'backL', 0, dict(h=.4)), ('football', 'backR', 0), ('thermos', 'foot', LIE), ('chair_bag', 'trunkL', 0), ('rubber_boots', 'trunkR', 0), ('lunchbox', 'trunkR', 0, dict(h=.5))],
  3: [  # 纯黑：爱熬夜的年轻人
   ('headphones', 'seat', 0), ('energy_can', 'foot', 0), ('gum', 'wheel', 0), ('energy_can', 'console', 0, dict(h=.35)), ('tickets', 'pdash', 0),
   ('burger', 'pseat', 0), ('fries', 'pseat', 0), ('backpack', 'rearR', 0), ('milktea', 'backC', LIE), ('necktie', 'rearL', 0, dict(h=.55)),
   ('shoebox', 'footR', 0), ('energy_can', 'backR', 0, dict(h=.7)), ('tennis_ball', 'backL', 0), ('skateboard', 'trunkL', 0), ('baijiu_bottle', 'trunkR', 0), ('shoebox', 'trunkR', 0, dict(h=.12, s=.7, v=.85))]},
 'sport': {
  1: [  # 明黄：玩滑板的
   ('headphones', 'seat_d', 0), ('energy_can', 'foot_d', 0), ('gum', 'console', 0), ('burger', 'seat_p', 0), ('sunglasses', 'foot_p', 0),
   ('tickets', 'dash_p', 0), ('tennis_ball', 'shelf', 0), ('energy_can', 'seat_in', 0, dict(h=.8)), ('fries', 'foot_p', 0),
   ('shoebox', 'frunk_l', 0, dict(h=.52, s=.6, v=.85)), ('football', 'frunk_r', 0), ('energy_can', 'frunk_r', 0)],
  2: [  # 银灰：刚下酒局的合伙人
   ('necktie', 'seat_d', 0, dict(h=.6)), ('tissue', 'foot_d', 0), ('cards', 'console', 0), ('briefcase', 'seat_p', 0), ('umbrella', 'foot_p', 0),
   ('golf_ball', 'dash_p', 0), ('beads', 'shelf', 0), ('tissue', 'foot_p', 0),
   ('cigar_box', 'frunk_l', 0), ('baijiu_bottle', 'frunk_l', 0), ('tea_tin', 'frunk_r', 0), ('thermos', 'frunk_r', LIE)],
  3: [  # 橙：接娃的奶爸
   ('cookie_box', 'seat_d', 0), ('straw_bottle', 'foot_d', LIE), ('crayons', 'console', 0), ('teddy', 'seat_p', 0), ('kid_shoes', 'foot_p', 0),
   ('tissue', 'dash_p', 0), ('tennis_ball', 'shelf', 0), ('lunchbox', 'seat_in', 0), ('crayons', 'foot_p', 0, dict(h=.3)),
   ('blanket', 'frunk_l', 0, dict(h=.6, s=.5, v=.8)), ('kid_shoes', 'frunk_r', 0, dict(s=.55, v=.85))]},
 'suv': {
  1: [  # 沙黄：爱钓鱼的老板
   ('rubber_boots', 'foot', 0), ('necktie', 'seat', 0), ('cards', 'wheel', 0), ('beads', 'console', 0), ('golf_ball', 'pdash', 0),
   ('briefcase', 'pseat', 0), ('cigar_box', 'rearL', 0), ('contract', 'rearR', 0), ('baijiu_bottle', 'rearC', 0),
   ('umbrella', 'backL', 0), ('tea_tin', 'backC', 0), ('tissue', 'backR', 0), ('baijiu_case', 'cargoL', 0), ('umbrella', 'cargo', 0, dict(h=.5, s=.7)), ('thermos', 'cargoR', LIE), ('rubber_boots', 'cargoR', 0, dict(s=.35, v=.7))],
  2: [  # 黑：独自露营的徒步客
   ('branch', 'foot', 0), ('gum', 'seat', 0), ('sunglasses', 'wheel', 0), ('energy_can', 'console', 0), ('trail_map', 'pdash', 0, dict(yaw=6)),
   ('hiking_boots', 'pfoot', 0), ('lunchbox', 'pseat', 0), ('backpack', 'rearR', 0), ('headphones', 'rearC', 0),
   ('energy_can', 'backL', 0, dict(h=.6)), ('thermos', 'backC', LIE), ('tissue', 'backR', 0), ('gas_tank', 'cargoL', 0, dict(h=.55)), ('tow_rope', 'cargoL', 0, dict(h=.12, s=.85)),
   ('chair_bag', 'cargo', 0, dict(h=.36, s=.8, v=.8)), ('shovel', 'cargo', 0), ('hiking_boots', 'cargoR', 0, dict(v=.55, s=.5))],
  3: [  # 银白：带狗踢球的情侣
   ('tennis_ball', 'foot', 0), ('burger', 'seat', 0), ('lipstick', 'wheel', 0), ('milktea', 'console', LIE), ('tickets', 'pdash', 0),
   ('energy_can', 'pfoot', 0), ('headphones', 'pseat', 0), ('leash', 'rearR', 0), ('tennis_ball', 'rearC', 0), ('shopping_bag', 'rearL', 0),
   ('football', 'backL', 0), ('fries', 'backC', 0), ('milktea', 'backR', LIE, dict(h=.5)), ('backpack', 'cargoL', 0, dict(h=.5)), ('skateboard', 'cargo', 0), ('football', 'cargoR', 0)]}}
