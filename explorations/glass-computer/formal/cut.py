"""Takes the storage out of the circuit, so that one clock cycle becomes a calculation.

    python formal/cut.py            build/glass_netlist.v -> build/formal/glass_cut.v

Every line of the netlist stays as it is, with two exceptions. The modules DFF, LAT,
REGBIT, ROM and RAM are left out, because storage.v has versions of them with extra
ports. And every instance of one of them gets these extra ports, connected to vectors
that become ports of the whole circuit:

    DFF \\pc[7].cell (.D(...), ...);
    DFF \\pc[7].cell (.D(...), ..., .held(pc_held[7]), .next(pc_next[7]), .clock(pc_clock[7]));

The fixed buses of docs/ARCHITECTURE.md become outputs called bus_go, bus_result and so on.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "build"
OUT = BUILD / "formal"

# Extra ports of the modules in storage.v: name -> (direction, width).
EXTRA = {
    "DFF": {"held": ("input", 1), "next": ("output", 1), "clock": ("output", 1)},
    "LAT": {"held": ("input", 1), "after": ("output", 1), "open": ("output", 1)},
    "REGBIT": {"held": ("input", 1), "shown": ("input", 1), "after": ("output", 1), "clash": ("output", 1),
               "open": ("output", 1)},
    "ROM": {"word": ("input", 32), "pins": ("output", 18)},
    "RAM": {"word": ("input", 32), "row_pins": ("output", 17), "ws_pins": ("output", 8),
            "we_pins": ("output", 32), "d_pins": ("output", 32), "dn_pins": ("output", 32)},
}
# One instance per line in the netlist: TYPE \name (.PIN(\net ), .PIN({\net , \net }), ...);
INSTANCE = re.compile(r"  (\w+) \\(\S+) \((\..*)\);")
PIN = re.compile(r"\.(\w+)\(([^()]*)\)")
FIXED_BUSES = """pc ir imm rs1 rs2 opb sum result target pcplus4 nextpc memrdata loaded storedata time
    go stall halted fault tick spk taken regwrite memwrite memread""".split()


def pins_of(text):
    """The connections of an instance: pin -> list of nets, highest bit first. A pin can also
    be tied to a constant."""
    constants = {"1'b0": "gnd", "1'b1": "vdd"}
    return {pin: [name or constants[bit] for name, bit in re.findall(r"\\(\S+) |(1'b[01])", nets)]
            for pin, nets in PIN.findall(text)}


def place(name):
    """Which vector a storage cell belongs to, and its number there.

    regs.x7[13].cell is bit 32 * 7 + 13 of the vector regs_x, rom5 is number 5 of rom.
    """
    register = re.fullmatch(r"regs\.x(\d+)\[(\d+)\]\.cell", name)
    if register:
        return "regs_x", 32 * int(register[1]) + int(register[2])
    m = re.fullmatch(r"([a-z_.]\w*(?:\.\w+)?)\[(\d+)\]\.cell|([a-z_.]\w*(?:\.\w+)?)\.cell|(rom|tab)(\d+)|(ram)", name)
    if not m:
        raise ValueError(f"storage cell with an unknown name: {name}")
    vector, number = (m[1], m[2]) if m[1] else (m[4], m[5]) if m[4] else (m[3] or m[6], None)
    return vector.replace(".", "_"), None if number is None else int(number)


def cut(netlist, buses):
    """The text of glass_cut.v. netlist: the text of glass_netlist.v; buses: the list "buses"
    of build/netlist.json with net names in place of numbers."""
    netlist = re.sub(r"`ifdef GLASS_BLACKBOX.*?`endif\n", "", netlist, flags=re.S)
    modules = re.findall(r"^module (\w+)(.*?)^endmodule$", netlist, flags=re.S | re.M)
    names = [name for name, _ in modules]
    if names[-1] != "glass" or len(set(names)) != len(names):
        raise ValueError(f"unexpected modules in the netlist: {names}")

    out = ["// Written by formal/cut.py from build/glass_netlist.v. Do not edit."]
    out += [f"module {name}{body}endmodule" for name, body in modules[:-1] if name not in EXTRA]

    head, *lines = modules[-1][1].splitlines()
    numbers = defaultdict(set)                      # (type, vector) -> numbers used
    body = []
    for line in lines:
        instance = INSTANCE.fullmatch(line)
        if instance and instance[1] in EXTRA:
            kind, name, pins = instance.groups()
            vector, number = place(name)
            if number in numbers[kind, vector]:
                raise ValueError(f"two storage cells called {name}")
            numbers[kind, vector].add(number)
            for port, (_, width) in EXTRA[kind].items():
                bits = "" if number is None else f"[{number}]" if width == 1 else f"[{width * number} +: {width}]"
                pins += f", .{port}({vector}_{port}{bits})"
            line = f"  {kind} \\{name} ({pins});"
        elif not instance and not re.fullmatch(r"  (input|output|wire|wand) \\\S+ ;", line):
            raise ValueError(f"line of an unknown form: {line}")
        body.append(line)

    ports = []
    for (kind, vector), used in numbers.items():
        if used == {None}:
            low, high = 0, 0
        else:
            low, high = min(used), max(used)
            if used != set(range(low, high + 1)):
                raise ValueError(f"numbers missing in {vector}: {sorted(used)}")
        for port, (direction, width) in EXTRA[kind].items():
            ports.append((direction, width * low, width * (high + 1) - 1, f"{vector}_{port}"))
    for bus in buses:
        if bus["name"] in FIXED_BUSES:
            ports.append(("output", 0, bus["width"] - 1, f"bus_{bus['name']}"))
            bits = ", ".join({"gnd": "1'b0", "vdd": "1'b1"}.get(n, f"\\{n} ") for n in reversed(bus["nets"]))
            body.append(f"  assign bus_{bus['name']} = {{{bits}}};")

    if not head.endswith(");"):
        raise ValueError("the header of module glass is not in one line")
    out.append(f"module glass_cut{head[:-2]}, {', '.join(name for *_, name in ports)});")
    out += [f"  {direction} [{high}:{low}] {name};" for direction, low, high, name in ports]
    return "\n".join(out + body + ["endmodule", ""])


def named_buses():
    netlist = json.loads((BUILD / "netlist.json").read_text())
    return [{**bus, "nets": [netlist["nets"][n] for n in bus["nets"]]} for bus in netlist["buses"]]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "glass_cut.v").write_text(cut((BUILD / "glass_netlist.v").read_text(), named_buses()))
