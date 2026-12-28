"""Estimate Fieldworks tool availability from a local Build 42 install.

Read ordinary item lists as data. Only the project's Lua runs in the test VM.
    python tools/loot.py --game "PATH_TO_PROJECTZOMBOID" [--write | --check]
"""
import argparse
import math
from pathlib import Path
import re

from lupa.lua51 import LuaRuntime
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
LUA = ROOT / "Fieldworks/42/media/lua"
REPORT = ROOT / "docs/Loot.md"
POOLS = {
    "GarageTools": "Garage",
    "BarnTools": "Farm barn",
    "GardenStoreTools": "Garden store",
    "CrateFarming": "Farming crate",
    "CrateGardening": "Gardening crate",
}
TRIALS = 1_000_000
SEED = 42_027


def installed(game):
    path = game / "media/lua/server/Items/ProceduralDistributions.lua"
    text = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8-sig"))
    pair = re.compile(r"""["']([\w.]+)["']\s*,\s*(\d+(?:\.\d+)?)\s*,?""")
    for name in POOLS:
        # Stop at the first items list. Optional junk has independent rolls.
        pool = re.search(r"(?m)^\s*" + name + r"\s*=\s*\{([^{}]*)\{([^{}]*)\}", text)
        if not pool or not re.search(r"\bitems\s*=\s*$", pool[1]):
            raise ValueError(f"Missing ordinary items list for {name} in {path}")
        rolls = re.search(r"\brolls\s*=\s*(\d+)\s*,", pool[1])
        pairs = pair.findall(pool[2])
        if not rolls or not pairs or pair.sub("", pool[2]).strip():
            raise ValueError(f"Unrecognized roll count or item/weight in {name}")
        yield name, max(1, int(rolls[1])), [(item, float(w)) for item, w in pairs]


def merged(game, multiplier):
    """Run the same event callback and fresh-item readiness checks as the mod."""
    lua = LuaRuntime()
    env = lua.globals()
    env.package.path = (LUA / "shared/?.lua").as_posix()
    lua.execute("""
        function isClient() return false end
        require "Fieldworks_Core"
        SandboxVars = {Fieldworks={}}
        ProceduralDistributions = {list={}}
        package.loaded["Items/ProceduralDistributions"] = true
        Events = {OnPreDistributionMerge={Add=function(callback) merge=callback end}}
        -- An empty inventory has zero doses regardless of the per-use volume.
        ZomboidGlobals = {farmingFluidContainerMillilitresPerUse=1}
        local empty = {size=function() return 0 end}
        local inv = {getItems=function() return empty end}
        local player = {getInventory=function() return inv end}
        function ready(id)
            local kind = id:match("^Fieldworks%.(%w+)$")
            local item = {
                getType=function() return kind end,
                getFullType=function() return id end,
                getModData=function() return {} end,
            }
            assert(Fieldworks.kind(item) and Fieldworks.gearReady(item), id)
            return Fieldworks.supply(player,kind,nil,true)>0
        end
    """)
    if multiplier is not None:
        env.SandboxVars.Fieldworks.LootMultiplier = multiplier
    active = env.Fieldworks.option("LootMultiplier")
    pools = env.ProceduralDistributions.list
    original = list(installed(game))
    for name, rolls, native in original:
        values = lua.table_from([part for pair in native for part in pair])
        pools[name] = lua.table(rolls=rolls, items=values)
    lua.execute((LUA / "server/Fieldworks_Loot.lua").read_text(encoding="utf-8-sig"))
    env.merge()
    env.merge()  # The callback must remain safe across reloads.
    result = {}
    for name, rolls, native in original:
        items = pools[name]["items"]
        pairs = [(items[i], items[i+1]) for i in range(1, len(items)+1, 2)]
        if pairs[:len(native)] != native:
            raise ValueError(f"Vanilla entries changed in {name}")
        added = pairs[len(native):]
        if len(dict(added)) != len(added) or bool(added) != (active > 0):
            raise ValueError(f"Unexpected additions or duplicate merge for {name}")
        tools = [(id.split(".")[-1], weight, env.ready(id)) for id, weight in added]
        result[name] = rolls, native, tools
    return active, result


def probability(weight):
    # Ordinary non-junk rolls compare a uniform integer in [0, 10000) against
    # a single-precision chance. Here all environmental multipliers are one.
    if not math.isfinite(weight) or weight < 0:
        raise ValueError(f"Invalid loot weight {weight}")
    ticks = np.float32(weight) * np.float32(100)
    return min(1, math.ceil(float(ticks)) / 10000)


def estimate(rolls, tools, rng):
    """Test each mod entry independently per roll. An item may drop twice."""
    hits = np.zeros(TRIALS, dtype=bool)
    dry = np.zeros_like(hits)
    misses = dry_misses = 1.0
    for _, weight, no_supplies in tools:
        p = probability(weight)
        misses *= (1-p)**rolls
        if no_supplies:
            dry_misses *= (1-p)**rolls
        for _ in range(rolls):
            match = rng.integers(10000, size=TRIALS, dtype=np.uint16) < round(p*10000)
            hits |= match
            if no_supplies:
                dry |= match
    rates = []
    for exact, samples in ((1-misses, hits), (1-dry_misses, dry)):
        observed = samples.mean()
        tolerance = 6*math.sqrt(exact*(1-exact)/TRIALS) + 1/TRIALS
        if abs(observed-exact) > tolerance:
            raise ValueError(f"Seeded estimate {observed} outside tolerance for {exact}")
        rates.extend((exact, observed))
    return rates


def generate(game, multiplier=None):
    active, data = merged(game, multiplier)
    rng = np.random.Generator(np.random.PCG64(SEED))
    out = [
        "# Fieldworks loot odds",
        "",
        f"Each row models **{TRIALS:,} containers** already assigned to that list. "
        "The percentage is the chance of at least one usable Fieldworks tool in one container. "
        "A visit to a building may include several eligible containers or none.",
        "",
        "The **supplied** player has the appropriate fuel, seed or treatment supplies. "
        "The **empty inventory** player can start work without any supplies. "
        "Both have a valid target and enough carrying capacity.",
        "",
        "| Container | Rolls | Supplied, exact | Supplied, simulated | Empty inventory, exact | Empty inventory, simulated |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    details = []
    comparison = {}
    for name, (rolls, native, tools) in data.items():
        rates = estimate(rolls, tools, rng)
        comparison[name] = rates
        out.append(f"| {POOLS[name]} | {rolls} | " + " | ".join(f"{p:.3%}" for p in rates) + " |")
        native_mean = rolls * sum(probability(w) for _, w in native)
        weights = ", ".join(f"{tool} {w:g}" + (" (ready)" if dry else "") for tool,w,dry in tools)
        details.append(f"| {name} | {len(native)} | {native_mean:.2f} | {weights or 'Disabled'} |")
    if active > 0:
        supplied = max(comparison, key=lambda name: comparison[name][0])
        dry = max(comparison, key=lambda name: comparison[name][2])
        out += [
            "",
            f"The best supplied odds come from **{POOLS[supplied].lower()}** containers. "
            f"With an empty inventory, **{POOLS[dry].lower()}** containers have the best odds.",
        ]
    out += [
        "",
        "## Where the rates come from",
        "",
        "The ready label marks tools that work with an empty inventory. The simulator calls the mod's "
        "loot merge, condition and supply checks using fresh items. A newly found powered machine has an empty tank.",
        "",
        "| Distribution | Native entries | Expected native hits | Fieldworks weights per roll |",
        "| --- | ---: | ---: | --- |",
        *details,
        "",
        "## Assumptions and limits",
        "",
        f"- Fieldworks LootMultiplier is **{active:g}**. Roll count, category and location multipliers are 1. "
        "The zombie density bonus is zero.",
        "- Each normal entry gets an independent check on every roll. For weight *w*, a hit requires "
        "a random integer from 0 through 9,999 to fall below 100 times *w*. "
        "Single precision matters. A weight of 0.15 yields a threshold of 15.000001, so 16 integers qualify.",
        "- For each tool the miss probability is (1 - hit probability) raised to the roll count. "
        "Multiplying all miss probabilities and subtracting from one gives the exact rate in this model.",
        "- Native hits use the installed weights and show expected item successes before capacity checks. "
        "They do not dilute the mod entries. The simulation draws only the Fieldworks checks. "
        "It excludes junk, other mods, space limits, room selection, looting history and respawns. "
        "Crowded containers can have lower odds.",
        "",
        f"Reproduce with Python, NumPy and Lupa using seed {SEED} (PCG64). "
        "The tool reads the installed ProceduralDistributions.lua and runs the mod's Fieldworks_Loot.lua offline.",
        "",
        '    python tools/loot.py --game "PATH_TO_PROJECTZOMBOID" --check',
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true", help="Refresh docs/Loot.md")
    action.add_argument("--check", action="store_true", help="Compare against docs/Loot.md")
    action.add_argument("--multiplier", type=float, help="Preview a custom Fieldworks loot setting")
    args = parser.parse_args()
    if args.multiplier is not None and not (0 <= args.multiplier <= 10):
        parser.error("LootMultiplier must be between 0 and 10")
    result = generate(args.game, args.multiplier)
    if args.write:
        REPORT.write_text(result, encoding="utf-8", newline="\n")
        print(f"Updated {REPORT.name} from {len(POOLS)} installed distributions")
    elif args.check:
        if REPORT.read_text(encoding="utf-8") != result:
            raise SystemExit("Loot report differs from the local weights or simulation. Review tools/loot.py output.")
        print(f"PASS {len(POOLS)} loot distributions, {TRIALS*len(POOLS):,} seeded containers")
    else:
        print(result, end="")
