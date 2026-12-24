"""#11 timeline (frames at 24 fps, from audio/words.json). NF = 144.04 s narration + 4.7 s quiet ending."""
NF = 3570
T = dict(
    # A  hook in flight over South Sumatra
    cut_a=226, stand=246, guns=286, hijacked=327, hostages=367,
    # B  Penang -> Bangkok, demands, Thailand refuses
    rise_b=452, penang=480, to_bkk=532, demands=569, deadline=718, dmk_low=790, refuse=871,
    # C  Jakarta: Benny names Sintong, crutches, hangar training
    rise_c=926, kmy_low=1012, benny=988, sintong=1038, injured=1119, crutches=1188,
    step1=1219, hangar=1296, train=1339, door=1413, steps=1455, seats=1492,
    # D  weapons: M16 too dangerous, MP5 chosen, jam, old ammo, new ammo, works
    step2=1551, m16=1607, mp5=1699, test=1822, jam=1849, old=1886, new=1945, retest=1980, works=2008,
    # E  to Bangkok, escape through the emergency exit, green light, night, teams creep
    step3=2042, fly=2099, dmk_day=2161, escape=2182, inside=2254, green=2318, night=2412, teams=2499, creep=2545,
    # F  assault
    t0240=2589, doors=2635, untung=2687, slides=2791, out=2843, clock=2893, down=2954, safe=3003,
    # G  the price, three days / three minutes, quiet morning
    price=3054, rante=3102, gugur=3193, three=3256, morning=3379, end=NF - 1,
)

# render chunks (one camera path; split only for Colab)
SHOTS = {"A": (0, 458), "B": (459, 958), "C": (959, 1550), "D": (1551, 2041), "E": (2042, 2588), "F": (2589, 3053), "G": (3054, NF - 1)}

# which sets each chunk needs
SETS = {"A": "woyla", "B": "woyla,dmk", "C": "kmy", "D": "kmy", "E": "woyla,dmk,kmy", "F": "woyla,dmk", "G": "woyla,dmk"}

# sky: (frame, state). Day over Sumatra -> sunset on the way north -> night in Bangkok and Jakarta ->
# sunrise flying back north -> 29/30 March day -> night of the 31st -> dawn after the assault
SKY = [(0, "day"), (500, "day"), (600, "gold"), (680, "sunset"), (760, "night"),
       (2070, "night"), (2120, "dawn"), (2165, "day"), (2330, "day"), (2400, "gold"), (2440, "sunset"), (2490, "night"),
       (3250, "night"), (3390, "dawn"), (NF - 1, "dawn")]
