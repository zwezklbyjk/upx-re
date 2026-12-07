# Dump an import address table to CSV with the names that resolve in the
# current program.
#
# Run this on the dumped and re-imported image, not on the packed file: the
# loader has already replaced each slot with a resolved pointer by then.
#
# args: <iat-address> <slot-count> [output.csv]
#
# @author Kenji Watanabe
# @category upx-re
# @runtime Jython
from java.io import FileWriter, PrintWriter

MAX_SLOTS = 0x1000


def parse_args():
    args = getScriptArgs()
    if len(args) < 2:
        raise RuntimeError("usage: <iat-address> <slot-count> [output.csv]")
    iat = toAddr(args[0])
    count = int(args[1], 0)
    if count < 1 or count > MAX_SLOTS:
        raise RuntimeError("slot count out of range: %d" % count)
    output = args[2] if len(args) > 2 else None
    return iat, count, output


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


def dump(iat, count, output):
    stream = PrintWriter(FileWriter(output)) if output else None
    emit = stream.println if stream else println
    emit("slot,address,pointer,symbol")
    for index in range(count):
        slot = iat.add(index * 4)
        try:
            pointer = toAddr(read_u32(slot))
        except Exception:
            emit("%d,%s,unreadable," % (index, slot))
            continue
        if pointer.getOffset() == 0:
            emit("%d,%s,0,<end>" % (index, slot))
            break
        emit("%d,%s,%s,%s" % (index, slot, pointer, resolve(pointer)))
    if stream:
        stream.close()
        println("wrote %s" % output)


iat, count, output = parse_args()
println("IAT %s, %d slot(s)" % (iat, count))
dump(iat, count, output)
