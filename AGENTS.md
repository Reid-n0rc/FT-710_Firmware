# AGENTS.md — FT-710 Firmware Analysis

Instructions for any agent (Claude, Codex, etc.) working in this repo. `CLAUDE.md` points here.

## Goals (in order)

1. Understand how the owner's Yaesu FT-710 works internally.
2. Find undocumented remote-control (CAT) commands and settings.
3. Eventually build custom firmware that extends the radio. **That work now lives in
   [Reid-n0rc/FT-710_Custom_Firmware](https://github.com/Reid-n0rc/FT-710_Custom_Firmware)** (moved 2026-10-28, with issues #102 → #1
   and #103 → #2). Put custom-firmware designs, patches and tests there; keep facts about the stock firmware here, so that repository
   can cite them. It pins this repository as a submodule and opens a sync pull request when `main` moves.

The first milestone is decoding every firmware image and committing Ghidra's decompiled output to `decomp/`.
**The end goal is [T24](docs/tasks/T24-source-recreation.md) (owner, 2026-10-30): recreated source for every image in `src/<image>/`, checked function by function against the firmware (byte match or differential emulation), so it can be modified.**

## Ground rules

- **Analyze and plan before acting.** Before you change anything, read the task file, check what the previous tasks produced, and write your approach into the task file's `## Plan` section.
- **Tasks and sub-tasks.** A session may work through as many tasks and sub-tasks as needed, but plan first: write the approach into the task file before executing. Split any task that won't fit in one context window into sub-task files (`T13a`, `T13b`, ...), and add each one as a row on the board so it is tracked as a GitHub sub-issue. Finish, document and commit each (sub-)task before starting the next.
- **Record findings as you go.** Facts go in `docs/` (hardware, formats, memory maps). Status goes in the task file. Never leave a finding only in chat.
- **Repo visibility: public, by the owner's decision (2026-10-28).** The owner made `origin` public and said "Leave it public". The repo holds output derived from Yaesu's copyrighted firmware (`decomp/`, `hdl/sdr/`, the docs), which the owner accepts. Still never commit raw firmware, decoded binaries, manuals or Ghidra projects (`Firmware/`, `build/`, `Manuals/`, `ghidra/` stay gitignored), and never publish anything from this project anywhere other than `origin`, its wiki, its GitHub Pages site and the owner's companion repository `Reid-n0rc/FT-710_Custom_Firmware` (public, created 2026-10-28; its own AGENTS.md governs it).
- **Git:** make incremental commits with clear messages. The owner has authorized pushing `main` to `origin` (github.com/Reid-n0rc/FT-710_Firmware) after commits, and the guide's generated pages (`tools/guide_to_wiki.py`) to its wiki (`FT-710_Firmware.wiki.git`). **GitHub Pages (owner's decision, 2026-10-28):** https://reid-n0rc.github.io/FT-710_Firmware/ is a landing page with the project highlights, pointing to the wiki, plus the CAT documents (`cat-undocumented.md`, `cat-commands.md`, `cat-commands-primary.md`) rendered from `docs/`. `site/` holds the landing page, layout and `build.py`, and `.github/workflows/pages.yml` deploys on every push to `main` that touches them. Edit the Markdown in `docs/`, never the generated pages. Never change the repo's visibility, and never tag, release, or push to any other remote.
- **Contributions (owner rule, 2026-10-28).** Anyone other than the repository owner or an admin must start every change with a GitHub issue and get it in through a pull request that links the issue (`Closes #N`). Nobody but the owner or an admin commits to `main` directly. This is enforced by the `main` branch ruleset (id 26043135, created 2026-10-28; the admin role bypasses it, and the owner holds that role) and the `issue-link` workflow; details in [CONTRIBUTING.md](CONTRIBUTING.md). Agents running with the owner's credentials (`gh` as Reid-n0rc) act as the owner.
- **Branches (owner rule, 2026-10-29): when a pull request is merged or closed, delete its branch** on `origin` and locally (and remove any agent worktree for it). GitHub deletes the head branch automatically on merge (`delete_branch_on_merge`, enabled 2026-10-29); closed-unmerged branches and local copies are still on you. Only `main` and branches with an open pull request or work in progress stay.
- **Merging (owner rule, 2026-10-30): always merge your own pull request** once its checks pass (green `issue-link` and any other check, no merge conflict, no unanswered review). Use a merge commit, as the earlier pull requests did; don't wait for the owner to say so.
- **Signed commits (owner rule, 2026-10-28): sign, but it is not enforced.** In the owner's container, the repo and the wiki clone sign with the SSH key `~/.ssh/ft710_signing_ed25519` (`gpg.format ssh`, `commit.gpgsign true`, repo-local config). The ruleset does not require signatures.
- **Don't touch the radio.** Anything that writes to the radio (flashing, EEPROM writes, untested CAT set-commands) needs the owner's explicit approval each time.
- **Simulation is not the radio.** Agents verify offline: static analysis, Ghidra, Python models, Verilator/iverilog, CPU emulators. Running anything on the radio, and any RF transmission, is arranged by the owner. Keep the two levels apart in every status line: write "verified offline (how)" or "verified on the radio (date, by whom)", never just "verified". A green emulator run is not evidence that an image is safe to flash. The FTX-1 project ([External references](#external-references-sister-projects)) had an image that passed its Unicorn VM tests but froze the real radio with a DATA ABORT, because Unicorn does not model aborts; they later withdrew a release audit based on simulation alone.

## Sources (not in git)

| Folder | Contents | Where to get it |
|---|---|---|
| `Firmware/` | `FT-710_{MAIN,DISPLAY,IFDSP,SDR}_V*.SFL` + update manual | https://yaesu.com/Files/BB2B47AE-1018-01AF-FAE48FDCB1919193/FT-710_Firmware_updata_202402.zip (unzip into `Firmware/`) |
| `Manuals/` | Operating manual, CAT manual, firmware update manual | https://yaesu.com/product-detail.aspx?Model=FT-710&CatName=HF%20Transceivers/Amplifiers ("Files" tab) |
| `Manuals/FT-710_CAT_OM_ENG_2306-C.pdf` | CAT manual, English rev 2306-C (current; the primary reference). yaesu.com resets connections from the Linux container, so the owner downloads it in a browser | https://www.yaesu.com/Files/4CB893D7-1018-01AF-FA97E9E9AD48B50C/FT-710_CAT_OM_ENG_2306-C.pdf |
| `Manuals/FT-710_CAT_OM_ENG_2211-A.pdf` | CAT manual, English rev 2211-A (older; still lists `EO`, and `VE` without a parameter) | https://www.simarud.no/files/simarud/Documents/FT-710_CAT_OM_ENG_2211-A.pdf |
| `Manuals/FT-710_CAT_OM_JPN_exseli.pdf`, `Manuals/FT-710_OM_JPN_exseli.pdf` | CAT manual (Japanese rev 2212-B) and operating manual (Japanese) | https://www.exseli.com/pdf/uploaded/manual_trn_809495519.pdf, https://www.exseli.com/pdf/uploaded/manual_trn_453178882.pdf |
| `Manuals/Renesas/` | Renesas RX651/RX65N hardware manual (r01uh0590), datasheet, handbook, RXv2 software manual (instruction set, r01us0071), technical updates | supplied by the owner (renesas.com) |
| `Manuals/FT-710_serv_2022.pdf` | Service manual / Technical Supplement (schematics, ICs) | https://www.radiomanual.info/schemi/YAESU_HF/FT-710_serv_2022.pdf |

**Input hashes.** `docs/inputs.sha256` pins the firmware download and the decoded images, and `tools/bootstrap.sh` checks them. When a hash does not match, stop and report the file, the expected hash and the actual hash, and find the input difference (a different region, package date or decoder version) before you analyze anything. Addresses in `docs/` only hold for the pinned images.

By the owner's decision (2026-10-28), the PDFs in `Manuals/` and the three canonical Ghidra projects (`ghidra/FT710_{MAIN,DISPLAY,IFDSP}`) are committed. `Firmware/`, `build/` (decoded binaries), per-task Ghidra copies (`ghidra/FT710_*_T*`) and lock files stay gitignored. Close Ghidra before committing a project, and commit project changes together with the `decomp/` re-export they produce.

## External references (sister projects)

Other people's work on the FT-710 and on the FTX-1, its sister radio, which shares the SFL container, the Renesas RX MAIN CPU and Yaesu's updater design. Use them for leads and cross-checks.

| Project | What it has | Licence |
|---|---|---|
| [Nikolay-Kha/ft710-internals](https://github.com/Nikolay-Kha/ft710-internals) (commit `c7b12bd`, 2026-10-05) | FT-710 SFL format notes and `decode_sfl.py`, and a MAIN patch that removes the TX band limits ("MARS mod") | Unlicense |
| [SernRounder/ftx1_rev](https://github.com/SernRounder/ftx1_rev) | FTX-1 DISPLAY/MAIN/IFDSP reverse engineering, SD-loaded plugins (FT8, CW, SSTV), a Unicorn VM of DISPLAY that runs the stock scheduler, RX instruction emulation of MAIN patches, protected-region baselines, and AI-workflow records (`docs/ai-workflow/*`: spec, plan, verify report, handoff). Written in Chinese. | GPL-3.0 |
| [sq9pd/Yaesu-FTX-1-mod](https://github.com/sq9pd/Yaesu-FTX-1-mod) | FTX-1 SWR-scan and custom-button mod that ftx1_rev builds on | see repo |
| [aleph-void/Ghidra-Rare, `RX/`](https://github.com/aleph-void/Ghidra-Rare/tree/876253cfdf7ad03a265e50335ae8964f53d7a202/RX) | The RX module ftx1_rev uses (`RX:LE:32:RXv2`). We don't need it: MAIN V01-12 uses no instruction that our module lacks ([tooling.md](docs/tooling.md#renesas-rx-processor-module-t05)). Listed so that nobody evaluates it again without a reason. | see repo |

- Clone them read-only into the session scratchpad or a gitignored folder, never into a tracked path. Pin and cite the commit.
- Anything they say about the FTX-1 is at most **[inference]** for the FT-710 until you find it in our images. Anything they say about the FT-710 is a lead until our tools or code confirm it. Example: ft710-internals says MAIN's cipher counter resets on each line (17 for lines that start `T5`). `tools/sfl_decode.py` decodes MAIN V01-12 as one continuous stream, and all 28,227 S-record checksums come out valid; ftx1_rev also found MAIN continuous. Trust what the checksums show.
- **Copying from ftx1_rev is allowed, under GPL-3.0 (owner's decision, 2026-12-02).** The owner accepts GPL-3.0 for files copied or adapted from it, including translations of its documents. Each such file starts with `SPDX-License-Identifier: GPL-3.0-only` (ftx1_rev's LICENSE is GPL version 3; change the identifier if its files say "or later") and a line naming the source file and commit, and says what was changed. With the first such file, add the licence text as `LICENSES/GPL-3.0.txt` and list the file in `THIRD_PARTY.md` (path, source, commit, licence). This covers those files only; it does not set a licence for the rest of the repository. Our own versions that only cite theirs need none of this. The other projects in the table have their own licences: check before you copy from them.
- Never send anything from this project to them (issues, pull requests, comments). The publishing rule under [Ground rules](#ground-rules) allows only `origin`, its wiki and Pages site, and the companion repository.

## Repo layout

```
AGENTS.md            this file
docs/
  hardware.md        CPUs, DSPs, FPGA, flash, buses per board (from service manual)
  sfl-format.md      .SFL container + payload encoding
  memory-maps.md     load addresses / memory maps per image
  cat-commands.md    documented vs firmware-discovered CAT commands
  custom-firmware.md feasibility of custom code/HDL: protections, recovery paths, toolchains, blockers
  analysis.md        quick reference: programs, headless point queries, offline emulators, where to read on
  baselines/         protected regions per image (JSON), checked by tools/protected_check.py
  getting-started.md newcomer manual: install, inputs, tools/bootstrap.sh, repo tour, conventions
  manuals.md         every manual/datasheet used, with source links (the PDFs are in Manuals/)
  inputs.sha256      SHA-256 of the firmware download and the decoded images (checked by bootstrap.sh)
  tasks/             one file per task; README.md is the index/status board
tools/               scripts (Python 3, stdlib preferred), catalogued in tools/README.md; bootstrap.sh rebuilds everything
decomp/<image>/      committed Ghidra decompiled C output per image
hdl/<image>/         hand-written HDL reconstructions (T15e)
build/               (ignored) decoded .bin images
ghidra/              canonical Ghidra projects FT710_{MAIN,DISPLAY,IFDSP} (committed; per-task copies ignored)
```

## Firmware images (package 2024-02)

| File | Header tag | Version | Date | Role (to confirm in T02) |
|---|---|---|---|---|
| FT-710_MAIN_V0112.SFL | MC | V01-12 | 2024-02-16 | Main CPU: control, CAT |
| FT-710_DISPLAY_V0108.SFL | PC | V01-08 | 2023-06-29 | Front-panel/display CPU |
| FT-710_IFDSP_V0101.SFL | ID | V01-01 | 2023-03-23 | IF DSP |
| FT-710_SDR_V0104.SFL | SR | V01-04 | 2023-03-24 | SDR unit (may include an FPGA bitstream) |

What we know so far about the SFL format: an ASCII `*` comment box, then one line with `<tag> <length> <hex checksum>`, then the payload. The payload is obfuscated by byte-wise subtraction of a fixed 43-byte key, with a salted CRC-32 in the header. It is fully decoded by `tools/sfl_decode.py` (T04). Full details live in `docs/sfl-format.md`.

## Tooling

- Ghidra 12.1.4 (Homebrew formula) + `openjdk@21`. Always run headless through `tools/ghidra-headless.sh`, which sets the JAVA_HOME Ghidra needs (the system default Java 11 won't work). Put projects under `ghidra/`. Details are in `docs/tooling.md`.
- Python 3 for the decoding tools. Run scripts that read firmware data with `python3 -I`.
- Record installed versions in `docs/tooling.md`.
- Machine limits (CPU/RAM caps, `ghidra-cap.sh`, `memgate.py`, the health log) apply only to the owner's local "tower" server and are documented in [docs/tooling.md](docs/tooling.md#owners-tower-server-hardware-caps). Elsewhere, including Claude Code cloud sessions, use the whole machine and call `tools/ghidra-headless.sh` directly.
- The owner authorizes installing community tooling (Ghidra extensions/processor modules, Homebrew/pip packages, source builds) when a task needs it. Prefer reputable sources, avoid sudo and system-wide default changes, and record each install (source, version, method, location) in `docs/tooling.md`.

## Task sizing

- One task has one clear deliverable that you can verify (a doc section, a script plus a test, or one image's decompile export).
- Never read a whole PDF or a whole decompile dump into context. Use `pdftotext` with page ranges, `grep`, and targeted reads.
- Process one firmware image per task. For huge output (decomp), commit it file by file and summarize it in docs. Don't paste it into chat.
- Finish each task with: the task file updated (status, findings, follow-ups), docs updated, and a local commit.
- **Fresh evidence before "done".** Before you mark a task done, re-run the commands that prove its deliverable (decoder, round-trip test, Ghidra export, simulation) and paste into the task file each command, its exit code, the SHA-256 of any image it produced or read, and the first failure if there was one. A result you remember from earlier in the session doesn't count. When a check also needs a build artifact (an ELF, a map file, a patched image), use the one from the same build.
- **Review in two passes** before you close a task with a large deliverable (a subsystem page, a decoder, a patch): one pass against the task's goal and deliverables, and one against this file's standards (claim labels, citations, figures, names matching Ghidra). Fix what you find or list it under follow-ups. A second agent that has not seen your reasoning makes a better reviewer for the first pass.
- **Lessons.** Each task file ends with a `## Lessons` section for mistakes and traps worth knowing next time (tool quirks, a misleading decompile, a wrong assumption). When the same lesson shows up in two tasks, move it into this file, under [Known pitfalls](#known-pitfalls), in the same commit.

## Documentation standard (owner requirement)

The owner wants **full documentation of all the code**, with figures wherever they show how things connect. Raw decomp output alone is not a deliverable.

- Code documentation lives in `docs/code/<image>/` (`main`, `display`, `ifdsp`, `sdr`) plus `docs/code/system.md` for the whole radio.
- Each image has an `README.md` overview (purpose, boot flow, memory map summary, task/main-loop structure, subsystem list with links) and one page per subsystem (for example CAT parser, band/VFO control, SD/update loader, UI, inter-CPU link, audio path). Each subsystem page has function tables (address, Ghidra name, inferred name, purpose), data structures and globals.
- **Figures:** use Mermaid in Markdown (it renders on GitHub). Use `flowchart` for module and call structure, `sequenceDiagram` for protocols and boot/update flows, and `stateDiagram-v2` for modes. Every overview needs at least a block diagram and a boot/control-flow figure. Keep each figure readable (around 25 nodes or fewer); split it rather than cram.
- Mark each claim **[fact]** (seen in code/data, cite the address) or **[inference]** (state the evidence and the reasoning that
  leads to it). **Never guess (owner rule, 2026-10-30):** do not add new **[guess]** claims, in docs, code comments, names,
  commit messages, PRs or answers. If the evidence does not support a claim, write it as an open question with what would
  settle it. The **[guess]** tags already in the docs stay as they are until someone proves, replaces or removes them.
- **Addresses depend on the version.** A [fact] cites the image and its version (`MAIN V01-12`), the address (the runtime address, plus the file offset when they differ) and the evidence: the instruction, xref, register write or data bytes you saw. If a newer firmware package is ever added, re-check every address in that image before you reuse it.
- **Recovery-critical code.** When you find code that boot, bank select, the SD updater, serial-boot recovery or a flash erase/write path depends on, add it to the image's baseline in `docs/baselines/` (`<IMAGE>_<version>_protected.json`: address range, what it is, the page that documents it) and to the table under "Protected regions" in `docs/custom-firmware.md`. `tools/protected_check.py` compares those ranges between the stock image and a modified one; the companion repository runs it on its patches. The idea is from the FTX-1 project's `protected.json` baselines.
- When you name functions in Ghidra, keep the project as the source of truth, re-export `decomp/<image>/` with `tools/ghidra/ExportDecomp.java`, and use the same names in the docs.
- **Progress figures (T23):** after any change to `decomp/` or `docs/code/`, run `python3 -I tools/readability_stats.py readme` and commit the updated block at the top of `README.md` (the website and the wiki copy it from there). Readability work (register names, structs, library signatures, naming batches) follows [docs/tasks/T23-readability.md](docs/tasks/T23-readability.md), including its redo steps for new firmware.

## Issue tracking (owner requirement)

Every task is mirrored as a GitHub issue in the repo: epic #1, one issue per task, and sub-tasks (`T10a`...) as sub-issues of their parent. `docs/tasks/` stays the source of truth. After any change to the board or a task file's status/findings, the parent agent runs `python3 -I tools/issues_sync.py`. It updates titles, bodies and status labels, comments on status changes, closes done tasks, and keeps `docs/tasks/issues.json`, which is committed along with the change. Background task agents don't run it, because the parent does. When you split a task, add the sub-task rows to the board (`T10a`, `T10b`, ...) so the sync creates the sub-issues.

## Watchdog / long-running work

- Give every long command a hard timeout. Ghidra headless runs take `-analysisTimeoutPerFile <sec>`, and the decompiler has a 60 s per-function limit inside `ExportDecomp.java`.
- Background agents write a heartbeat: append `<ISO time> <task> <step>` to `$HB_DIR/<task>` (the parent gives you `HB_DIR`) after each major step, at least every ~10 minutes of work. The parent's watchdog treats a heartbeat older than 30 minutes as stalled.
- If a tool or connection fails, retry with backoff before giving up. Record unrecoverable failures in the task file.

## Known pitfalls

Traps that have already cost time, here or in the sister projects. Add to this list (see "Lessons" under [Task sizing](#task-sizing)).

- **Emulators hide faults.** Emulators don't take the CPU's data and alignment aborts the way the real core does. In the FTX-1 setup, Unicorn did not reproduce an abort that froze the real radio. They also don't model cache coherency, and they run DMA and interrupts only as far as someone has written stubs. In DMA-completion and interrupt paths, check a length field against its limit before you read the payload. The FTX-1 freeze came from reading a frame's payload before validating its count.
- **SFL trailing bytes.** Decoders that strip trailing `0x0D`/`0x0A` from the payload lose real data whenever the cipher output happens to end in those bytes, which is content-dependent and so intermittent (FTX-1 `decode_sfl`). Cut by the header's length, and keep `tools/test_sfl_roundtrip.py` byte-exact.
- **Long work starves the stock tasks.** On FTX-1, a decode in a priority-6 task held the CPU for about 1.9 s, starved the UI task and tripped MAIN's 1500 ms heartbeat to DISPLAY. Whether the FT-710's CPUs watch each other the same way is an open question; a timeout check in the MAIN–DISPLAY link code would settle it. Record any heartbeat or timeout you find in `docs/code/system.md`.
- **Committed Ghidra projects are owned by `root`.** On any other account, headless Ghidra stops with `NotOwnerException`. Copy the project to a per-task name and set the owner in the copy's `project.prp` ([analysis.md](docs/analysis.md#2-point-questions-headless)). Don't change the owner in the committed project.
- **Build traps for patch code** (fixed-size code caves, `--gc-sections` pulling in compiler runtime, freestanding vs libc targets) belong in the companion repository's AGENTS.md, not here.
