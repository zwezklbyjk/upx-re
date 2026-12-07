# Decode the UPX tail jump and define the original entry point.
#
# Expects stub_scan.py to have run first. The first POPAD followed by a
# rel32 JMP outside the stub is decoded, the target is disassembled, and a
# function named `original_entry` is created there.
#
# @author Kenji Watanabe
# @category upx-re
# @runtime Jython

POPAD = 0x61
JMP_REL32 = 0xe9
MAX_STUB = 0x2000
TAIL_WINDOW = 16


def read_u8(address):
    return currentProgram.getMemory().getByte(address) & 0xff


def read_u32(address):
    memory = currentProgram.getMemory()
    value = 0
    for i in range(4):
        value |= (memory.getByte(address.add(i)) & 0xff) << (8 * i)
    return value


def signed32(value):
    return value - 0x100000000 if value & 0x80000000 else value


def entry_point():
    points = currentProgram.getSymbolTable().getExternalEntryPointIterator()
    if not points.hasNext():
        raise RuntimeError("program has no external entry point")
    return points.next()


def find_oep(entry):
    for offset in range(MAX_STUB):
        try:
            if read_u8(entry.add(offset)) != POPAD:
                continue
        except Exception:
            break

        for delta in range(TAIL_WINDOW):
            jump = entry.add(offset + delta)
            try:
                if read_u8(jump) != JMP_REL32:
                    continue
                rel = signed32(read_u32(jump.add(1)))
                target = jump.add(5 + rel)
            except Exception:
                continue
            stub_start = entry.getOffset()
            target_offset = target.getOffset()
            if not (stub_start <= target_offset <= entry.add(MAX_STUB).getOffset()):
                return offset, jump, target
    return None


def trace():
    entry = entry_point()
    found = find_oep(entry)
    if found is None:
        println("no POPAD/JMP tail found after %s" % entry)
        return

    offset, jump, target = found
    println("POPAD at +0x%x, JMP at %s -> %s" % (offset, jump, target))
    createBookmark(jump, "INFO", "upx-re", "tail jump to OEP")

    disassemble(target)
    function = getFunctionAt(target)
    if function is None:
        function = createFunction(target, "original_entry")
    if function is not None:
        function.setComment("UPX tail jump destination, stub offset +0x%x" % offset)
        println("defined original_entry at %s; dump from here" % target)
    else:
        println("could not create function at %s" % target)


trace()
