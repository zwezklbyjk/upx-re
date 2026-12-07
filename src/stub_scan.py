# Scan the entry point of the current program for a UPX-style x86 stub.
#
# Reports the pushad/prologue offset and every POPAD - JMP tail candidate
# inside the first MAX_STUB bytes, with the distance from the entry point.
# Nothing is patched; this only leaves bookmarks for oep_trace.py.
#
# @author Kenji Watanabe
# @category upx-re
# @runtime Jython
from ghidra.program.model.symbol import SourceType

PUSHAD = 0x60
POPAD = 0x61
MOV_ESI = 0xbe
JMP_REL32 = 0xe9
MAX_STUB = 0x2000
TAIL_WINDOW = 16
PUSHAD_WINDOW = 8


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


def has_prologue(entry, offset):
    """UPX 3.x starts with PUSHAD; 4.x saves registers one by one."""
    for i in range(PUSHAD_WINDOW):
        if read_u8(entry.add(offset + i)) == PUSHAD:
            return True
    for i in range(PUSHAD_WINDOW):
        address = entry.add(offset + i)
        if read_u8(address) in (0x50, 0x51, 0x52, 0x53, 0x56, 0x57, 0xbe):
            continue
        return False
    return False


def scan():
    entry = entry_point()
    println("entry point: %s" % entry)
    if not has_prologue(entry, 0):
        println("no UPX prologue in the first %d bytes" % PUSHAD_WINDOW)
        return

    createBookmark(entry, "INFO", "upx-re", "UPX stub prologue")
    candidates = 0
    for offset in range(MAX_STUB):
        try:
            if read_u8(entry.add(offset)) != POPAD:
                continue
        except Exception:
            break

        for delta in range(TAIL_WINDOW):
            target_address = entry.add(offset + delta)
            try:
                if read_u8(target_address) != JMP_REL32:
                    continue
                rel = signed32(read_u32(target_address.add(1)))
                target = target_address.add(5 + rel)
                # The OEP normally sits below the stub, so check both sides.
                stub_start = entry.getOffset()
                target_offset = target.getOffset()
                if stub_start <= target_offset <= entry.add(MAX_STUB).getOffset():
                    continue
            except Exception:
                continue

            candidates += 1
            note = "tail jump after POPAD at +0x%x -> %s" % (offset, target)
            createBookmark(target_address, "INFO", "upx-re", note)
            println(note)

    println("%d tail candidate(s)" % candidates)


scan()
