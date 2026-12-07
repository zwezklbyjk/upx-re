# upx-re

Ghidra helper scripts for reversing UPX-packed x86 PE files. They do not
unpack the binary for you: they locate the stub, mark the original entry
point, and rebuild the import table so the decompiler has something to work
with after you dump the image.

Tested against UPX 3.96 and 4.2 stubs in Ghidra 11.1. Newer stubs that
replace `pushad` with explicit register saves are detected through the
`mov`/`lea` prologue heuristic in `stub_scan.py`.

## What the stub looks like

The entry point is a single `pushad`, followed by the compressed block
pointer and the loader loop. From a sample built with `upx --best`:

```
0040E000  60              PUSHAD
0040E001  BE 00B04000     MOV ESI, 0x40B000   ; compressed block
0040E006  8DBE 00F0FFFF   LEA EDI, [ESI-0x1000]
0040E00C  57              PUSH EDI
0040E00D  83CD FF         OR EBP, -1
0040E010  EB 10           JMP 0x40E022
...
0040E3A2  61              POPAD
0040E3A3  E9 58E7FFFF     JMP 0x40C700        ; original entry point
```

`POPAD` immediately followed by a relative `JMP` is the reliable end marker
for 3.x. The jump target is the OEP; everything before it is disposable.

## Install

Copy the `src/` scripts into `$GHIDRA_HOME/Ghidra/Features/Base/ghidra_scripts/`
or point the Script Manager at this directory:

```
Window > Script Manager > Script Directories > add /path/to/upx-re/src
```

Then refresh the Script Manager and run the scripts from `Tools > upx-re`.

## Usage

1. Load the packed PE, accept the default analysis.
2. Run `Scan stub` (`stub_scan.py`). It bookmarks the entry and every
   candidate tail jump with the distance from the entry.
3. Run `Trace OEP` (`oep_trace.py`) to decode the tail jump and create the
   function at the target. This is the address you dump from.
4. After dumping and re-importing the image, run `Dump imports`
   (`restore_imports.py`) with the IAT address and entry count to emit a CSV
   of slot, pointer, and resolved symbol.

Script arguments are comma-free command strings; pass them after `--` in the
headless runner:

```
analyzeHeadless /tmp/proj sample -process sample.exe \
    -scriptPath src -postScript restore_imports.py 0x40A120 0x40
```

## Layout

```
src/stub_scan.py        entry/stub signature scan, tail-jump candidates
src/oep_trace.py        decode the tail jump, define the OEP function
src/restore_imports.py  resolve IAT slots to names for the rebuilt image
docs/iat-schema.md      CSV/JSON field reference for the import dump
```

## Limits

- x86 only; the AMD64 stub saves registers explicitly and uses a different
  tail sequence.
- The scanner reports candidates rather than picking one. UPX's own
  `--force` variants reorder the stub enough that a human still has to look.
- Import names only resolve if the dump was re-imported with the same image
  base, otherwise every slot comes back as `sub_<addr>`.

## License

MIT, see `LICENSE`.
