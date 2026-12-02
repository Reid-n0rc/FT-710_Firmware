# Analysis quick reference

One page for answering a question about the stock firmware: which program to open, how to ask Ghidra a point question
without the GUI, how to run code in an emulator, and where to read on. It follows the layout of the FTX-1 project's
analysis guide ([SernRounder/ftx1_rev, `docs/analysis.md`](https://github.com/SernRounder/ftx1_rev/blob/main/docs/analysis.md));
the content is ours. Set-up is in [getting-started.md](getting-started.md), tool versions in [tooling.md](tooling.md).

Every address on this page and in `docs/` holds for the images pinned in [inputs.sha256](inputs.sha256) only. When you
report a finding, give the image and version, the address and what you saw there (AGENTS.md, "Documentation standard").

## 1. Programs

| Image | Decoded input | Ghidra project / program | Language | Load base | Details |
|---|---|---|---|---|---|
| MAIN V01-12 | `build/FT-710_MAIN_V0112.bin` (512 KiB, gaps 0xFF) | `FT710_MAIN` / `FT-710_MAIN_V0112.bin` | `rx62t:LE:32:default` (community RX module with our fixes) | 0xFFF80000 | [memory-maps.md](memory-maps.md#main-mc-image-ft-710_main_v0112sfl--t05) |
| DISPLAY V01-08 | `build/FT-710_DISPLAY_V0108.bin` | `FT710_DISPLAY` / `FT-710_DISPLAY_V0108.bin` | `ARM:LE:32:v7` | 0x20100000 (file offset = address − 0x20100000) | [memory-maps.md](memory-maps.md#display-pc-image-ft-710_display_v0108sfl--t06) |
| IFDSP V01-01, M33 | `build/FT-710_IFDSP_V0101.bin` | `FT710_IFDSP` / `FT-710_IFDSP_V0101.bin` | `ARM:LE:32:v8-m` | 0x08000000 (XIP) | [memory-maps.md](memory-maps.md#ifdsp-id-image-ft-710_ifdsp_v0101sfl--t07) |
| IFDSP V01-01, HiFi4 | `build/FT-710_IFDSP_V0101_hifi4.bin` | `FT710_IFDSP` / `FT-710_IFDSP_V0101_hifi4.bin` | `Xtensa:LE:32:rt600hifi4` (generated, FLIX-aware) | see memory-maps.md | same |
| SDR V01-04 | `build/FT-710_SDR_V0104.bin` (bitstream) | none: FASM → netlist → Verilog | | | [code/sdr/](code/sdr/README.md), [hdl/sdr/](../hdl/sdr/README.md) |

The SHA-256 of each decoded input is in [inputs.sha256](inputs.sha256). `tools/bootstrap.sh` rebuilds all of it and
compares the result with the repo.

## 2. Point questions, headless

All runs go through `tools/ghidra-headless.sh` (it sets JDK 21). Work on a per-task copy of the project
(`ghidra/FT710_<IMAGE>_T<task>`, gitignored), never on the committed one. The committed projects were built as user
`root` in the owner's container, and Ghidra refuses a project whose owner is someone else
(`NotOwnerException: Project is owned by root`), so the copy also sets the owner to you:

```sh
N=FT710_DISPLAY_Tq                                  # any name that matches FT710_*_T*
cp -R ghidra/FT710_DISPLAY.rep ghidra/$N.rep && cp ghidra/FT710_DISPLAY.gpr ghidra/$N.gpr
sed -i.bak "s/VALUE=\"root\"/VALUE=\"$USER\"/" ghidra/$N.rep/project.prp

H="tools/ghidra-headless.sh $PWD/ghidra $N"
P="-process FT-710_DISPLAY_V0108.bin -noanalysis -readOnly -scriptPath tools/ghidra"

# disassembly of a function, or N instructions from an address
$H $P -postScript DumpListing.java /tmp/l.txt boot_select_bank 0x20103E74:40

# decompile the functions that contain these addresses or have these names
$H $P -postScript DumpFuncs.java /tmp/f.c 0x20110F0C fwobj_display_run

# who refers to an address (code and data references, with the containing function)
$H $P -postScript XrefsList.java 20103e74 20103dd0

# every function as TSV (entry, name, size, block); filter by range with awk
$H $P -postScript ExportFuncList.java /tmp/funcs.tsv
```

`-noanalysis -readOnly` keeps the copy unchanged. These four commands were run this way on macOS (Ghidra 12.1.4) on
2026-12-02. For MAIN use `FT710_MAIN` and `FT-710_MAIN_V0112.bin`; for the IFDSP programs use `FT710_IFDSP` and the program
names from the table. More scripts (p-code of one instruction, statement addresses per decompiled line, undefined
ranges, struct accesses) are catalogued in [tools/README.md](../tools/README.md).

Without Ghidra: `decomp/<image>/functions.tsv` lists every function with its file, and `grep -rn <name> decomp/<image>/`
finds callers by name. The decompiled C is the committed export, so it matches the project.

**When the decompile looks wrong**, read the disassembly (`DumpListing.java`) before you write a **[fact]**. Known
limits are listed in each `decomp/<image>/INDEX.md`.

## 3. Running code offline

| Question | Tool | What it models |
|---|---|---|
| Does DISPLAY boot, and what does it touch on the way? | `tools/display_boot_emu.py` | Unicorn from the reset vector into the kernel, the tasks and the GUI loop, with injected interrupts and a write watch on a RAM range |
| Does a recreated function behave like the original? | `tools/equiv_main_emu.py`, `equiv_display_emu.py`, `equiv_m33_emu.py`, `equiv_hifi4_emu.py` | differential emulation, function by function (T24) |
| Is the RX or Xtensa SLEIGH right for an instruction? | `tools/rx_semcheck.py`, `tools/xtensa_semcheck.py` | Ghidra p-code against a second decoder or the manual |
| What does the FPGA do on its UART link? | `hdl/sdr/sim/` (Verilator, iverilog) | the recovered netlist, cycle by cycle |
| Does a modified DISPLAY image leave boot and update code alone? | `tools/protected_check.py` with [baselines/DISPLAY_V0108_protected.json](baselines/DISPLAY_V0108_protected.json) | byte comparison of the protected regions only |

Each tool's header says what its machine model leaves out. None of them models everything the radio does: emulators
don't take the CPU's aborts the way the real core does, and peripherals are stubs. Say "verified offline" and name the
tool; only the owner verifies on the radio (AGENTS.md, "Simulation is not the radio").

## 4. Where to read on

- The whole radio: [code/system.md](code/system.md) (block diagrams, inter-CPU protocols, power-on, update, CAT, TX);
  its §8 lists contradictions and open questions.
- Per image: `docs/code/{main,display,ifdsp,sdr}/README.md` and the subsystem pages they link.
- Update and recovery paths, and what a patch must not touch: [custom-firmware.md](custom-firmware.md).
- The firmware file format: [sfl-format.md](sfl-format.md).
- Other projects on this radio family, and how to use them: AGENTS.md, "External references".

## 5. A task you can hand to an AI agent

> Read AGENTS.md and docs/analysis.md. Check the inputs against docs/inputs.sha256; if a hash differs, report the file,
> the expected and the actual hash, and stop. Then answer: *\<question\>*. Work offline only. For every claim give the
> image and version, the address, and the instruction, reference or data you saw, and mark it [fact] or [inference].
> If the evidence doesn't settle it, write an open question and say what would settle it. Finish by re-running the
> commands that support your answer and list each command with its exit code.
