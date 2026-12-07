# Emit an import map as JSON for diffing two dumps of the same sample.
#
# Same resolution rules as restore_imports.py, but the output is structured
# and carries the image base, so a `jq -S` diff shows exactly which slots
# moved between builds.
#
# args: <iat-address> <slot-count> <output.json>
#
# @author Kenji Watanabe
# @category upx-re
# @runtime Jython
import json
from java.io import FileWriter

MAX_SLOTS = 0x1000


def parse_args():
    args = getScriptArgs()
    if len(args) < 3:
        raise RuntimeError("usage: <iat-address> <slot-count> <output.json>")
    iat = toAddr(args[0])
    count = int(args[1], 0)
    if count < 1 or count > MAX_SLOTS:
        raise RuntimeError("slot count out of range: %d" % count)
    return iat, count, args[2]


def read_u32(address):
    memory = currentProgram.getMemory()
    value = 0
    for i in range(4):
        value |= (memory.getByte(address.add(i)) & 0xff) << (8 * i)
    return value


def resolve(pointer):
    symbol = currentProgram.getSymbolTable().getPrimarySymbol(pointer)
    if symbol is not None:
        return symbol.getName(True)
    function = getFunctionAt(pointer)
    if function is not None:
        return function.getName()
    return "sub_%x" % pointer.getOffset()


def is_internal(pointer):
    block = currentProgram.getMemory().getBlock(pointer)
    return block is not None and block.isLoaded()


def build(iat, count):
    slots = []
    for index in range(count):
        slot = iat.add(index * 4)
        try:
            raw = read_u32(slot)
        except Exception:
            break
        if raw == 0:
            break
        pointer = toAddr(raw)
        slots.append({
            "index": index,
            "address": str(slot),
            "pointer": str(pointer),
            "symbol": resolve(pointer),
            "internal": is_internal(pointer),
        })
    return {
        "schema": 1,
        "image_base": str(currentProgram.getImageBase()),
        "iat": str(iat),
        "slots": slots,
    }


iat, count, output = parse_args()
payload = build(iat, count)
writer = FileWriter(output)
writer.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
writer.close()
println("wrote %d slot(s) to %s" % (len(payload["slots"]), output))
