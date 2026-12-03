Open RF Soft-IP Project Memory

## Current milestone — 2026-10-01 — Milestone 5A.1 physical high-purity PASS

Supersedes all earlier “high-purity physical validation not performed” statuses.
Operator reports manually loading build/lifcl40/high_purity_capture.bit successfully,
JP2 shorted / JP1 open, D3 ON (capture done) / D4 OFF (no error). FT2232H channel-B
I²C reader succeeded: “Saved 1024 samples; RFC2; no numerical correctness claim”.
Board powered off. Physical loading/readback provenance is operator-reported;
exact numerical agreement below was independently measured offline from disk.

Read AGENTS.md and all 1492 prior memory lines, inspected existing Git state.
No FPGA/USB/JTAG/I²C access, programming, synthesis/P&R/bitstream rebuild, production
or capture RTL/model/decoder changes, commit/push, or next architecture work.
Existing M5 working-tree changes were retained, including chirp_controller.sv.

Evidence pinned before analysis in
reports/high_purity_physical_verification/evidence_manifest.json:
- reports/hardware_capture/high_purity_1024.csv: 25318 bytes, 1024 data rows,
  1025 physical lines including header; SHA256
  d90676b2796dce1993dc3756796df85f03ddd10a45332cc22f80b871d2d3b52d.
- reports/hardware_capture/high_purity_1024.bin: 5136 bytes; SHA256
  a330767ded866da6afb130b27300448921d562ead2fba65afed027f73783b964.
- Prepared/loaded bitstream SHA256 remains
  206f10e0fd0d69f60f4fae54c2ea8535497e5fe8818cf2dbf2cc27222277233e.
CSV/BIN bytes, compact physical evidence, production/capture/model/decoder sources,
clock constraint, latency documentation and bitstream hashes verified unchanged
again after analysis/regression. Original physical evidence never overwritten.

CSV structure valid: exact columns, sequential indices0..1023, signed18-bit range,
binary flags, no duplicates/gaps/reordering. Existing pure RFC2 decoder rerun:
version2, done1, gap/error0, count1024, record5bytes, component18bits, reserved0;
all1024 decoded raw records exactly equal CSV (zero raw-vs-CSV mismatches).
Independent unchanged models/python/high_purity.py supplies expected samples;
no RTL LUT constants, captured amplitudes, tolerance, normalization or offset search.
Configuration read from physical production wrapper and checked against independent
rational helper: native12MHz, start768614336404564651, signedstep+230607361657535,
length10000, repeatOFF, heldstart/enable1, fourresetedges, initialphase0,
64-bit modulo phase/word, top16phasebits, quarterwave, signed18-bit symmetric
nearest/ties-away +/-131071, Icos/Qsin, ditherOFF.

Explicit timing: E0startaccept/no sample, E1ROMadmission, E2sample0/valid/start,
E3capturestore writes pre-edge sample0 atindex0. NCO2activeedges inclusive,
markerextra1edge overcompact, capture1edge; comparison alignment offset0.
1024 physical samples compared: I0,Q0,valid0,chirp_start0,chirp_end0 mismatches;
records with any mismatch0; first mismatch indices allnull; max/RMSI/Qerror0.
First tuple(index,I,Q,valid,start,end)=(0,131071,0,1,1,0).
Last=(1023,70186,110695,1,0,0). First record exactly matches. One start at0,
allvalid1, allend0 correctly: end at9999 lies outside capturedprefix.
Compact preserved physical evidence also recomputed:1024records,allfivefields0,
zeroalignment/max/RMSerrors, rawCSVexact; comparison table in report.

Created analysis/verify_high_purity_hardware.py and
analysis/test_high_purity_hardware.py. Script verifies persistent evidence/source
manifest, rejects malformed data before numerical comparison, recreates independent
reference with documented capture latency, compares exactly, writes CSV/JSON/report
and data-derived figures; returns nonzero on mismatch/rejected evidence. Tests add
malformed CSV, each-field single-code mismatch, no silent shift, manifest tampering,
rawCSV disagreement/absence and closed-form phase checks.

Actual regression command:
.venv/bin/python -m pytest -q verification/pytest/test_high_purity_model.py verification/pytest/test_production_modes.py fpga/lifcl40/high_purity_capture/test_high_purity_format.py fpga/lifcl40/high_purity_capture/test_high_purity_capture.py analysis/test_hardware_verification.py analysis/test_high_purity_hardware.py fpga/lifcl40/capture/test_format.py
Result:87passed in53.05s,exit0. Includes HPmodel, compact/HPproduction tone/chirp RTL,
RFC2format, HPcapture/transport simulations, prior compact physical analysis tests
and new physical-analysis fault injection. RTL runners use Verilator --Wall;
transport signals simulated only. No synthesis rerun: Milestone5 results retained.
.venv/bin/python analysis/verify_high_purity_hardware.py ran twice successfully,
final run incorporates regression result. Artifact audit independently verifies
1024 comparisonCSVrows,allfivefields,hash preservation,reportlinks and3PNGdimensions.
Git diff --check passed. No test failures or permission escalation.

Deliverables:
- reports/milestone5a1_high_purity_hardware_vs_python.md
- reports/high_purity_physical_verification/{evidence_manifest.json,
  high_purity_1024_comparison.csv,comparison_results.json,offline_regression.log,
  regression_results.json,artifact_audit.json}
- reports/high_purity_physical_verification/figures/fpga_vs_python_high_purity_iq.png
- reports/high_purity_physical_verification/figures/fpga_python_high_purity_error.png
- reports/high_purity_physical_verification/figures/high_purity_physical_validation_summary.png
All3figures visually inspected; firsttwo2520x1350,summary2520x1980; readable.
Only this memory modified among previous documentation; other new files above.

PHYSICAL HIGH-PURITY FPGA DIGITAL WAVEFORM VALIDATION: BIT-EXACT PASS
Proven for tested1024-sampleprefix/configuration: physical implementation executes
onLIFCL-40, full18-bit I/Q survives RFC2/hostreadback and markers align exactly with
independent model. No uncaptured end assertion/fullchirp or universalconfiguration
proof. Not analogDAC,RFphase-noise,analogSFDR,GHzcarrier,400MHzphysicalRFbandwidth,
multi-lane,CandidateD,externalRFchainperformance. No spectralclaim fromthiscapture.
Recommended next: review Milestone5/5A artifacts, then decide whether to make a
separate Git milestone/commit. No automatic commit or push. Stop offline here.

## 2026-09-29 — Git hygiene / Milestone 4 committed locally

User superseded integration work with compact-only public repository preparation.
Read AGENTS.md and entire1442-line memory, inspected Git before edits: existing
root repository, master, no commits/tracked files, no remote. Same project folder;
no second copy/worktree/shadow repository. Created exactly one local root commit:
71691d62aa119ca9bd8ddc7cbf01222e80a7b4a0
Milestone 4: physically validate compact FMCW waveform engine
No push, remote, repository creation, tag, FPGA access/programming or bitstream rebuild.

92 public files: compact source/models/tests, board bring-up/capture scripts and
constraints, curated README and docs/architecture.md,verification.md,
physical_validation.md plus cleaned numerical/manual contracts. Three original
verification PNGs copied to docs/images. CSV/BIN copied unchanged to
examples/physical_capture with provenance/hashes/commands. Original evidence
unchanged. .gitignore excludes environments/builds/waveforms/internal reports/
tool downloads; no global PNG ignore. AGENTS.md and this memory ignored, not
committed. .gitattributes preserves CSV CRLF bytes and hash across checkouts.
Analysis CLI now accepts --input-dir, defaults public example and writes derived
reports/hardware_verification. Frequency script likewise uses public input.
Added physical-example hash/exact regression; ensured chirp trace runner creates
ignored waveform directory in fresh layouts. No numerical model/production RTL
working-tree edit in this task. Original README/report index snapshots preserved
under reports/git_hygiene for M5 history.

Critical staging separation: reconstructed original chirp_controller.sv and proved
SHA2563114401bc4169016bb5ad3d587aaabd147bff58894e0feebf6da74189b05d980 against
reports/high_purity_integration/compact-before.json. Put original blob ONLY in Git
index, never reverted M5 working source. Simulator-only source substitution tested
this exact original. All pre-integration protected compact source hashes match
committed versions. M5 controller changes remain unstaged; 31 inventoried M5 files,
including high_purity_capture.bit, remain byte-identical. No M5 production/RFC2
files/reports committed. M3.5 experiments and other non-public history also remain
untracked/ignored; source not deleted.

Actual checks:147 compact Python/chirp/format/hardware-analysis tests PASS0.58s;
16 compact RTL/board/capture runners PASS82.15s with original M4 controller.
Offline plot/comparison and frequency commands PASS(public example, derived output
reports/git_hygiene/offline_comparison).1024samples,allfivefields0mismatch,
zerooffset/max/RMSerror,rawCSVexact. Secret/local-path scans, staged allowlist,
full patch scan, public links, Python parse, shell syntax and git diff--checkPASS.
Postcommit all92blobs verified against audited hashes; exactly1commit,emptyindex,
only tracked unstaged file chirp_controller.sv;no remote. No synthesis rerun needed;
previous engineering synthesis/physical evidence retained, not claimed rerun.
Initial index mutation blocked by read-only sandbox; explicitly approved escalation
staged and committed. No automatic approval rejection. Final local report:
reports/git_milestone4_commit.md; audit/manifests/log/status/patch under
reports/git_hygiene. Next: public publishing only if separately requested; retain
M5 uncommitted for later supervised physical validation and separate commit.

## Current milestone — 2026-09-29 — Milestone 5 COMPLETE

HIGH-PURITY PRODUCTION INTEGRATION: PASS. Physical high-purity validation NOT
PERFORMED. Next: Milestone5A user-supervised physical FPGA validation only.
Read AGENTS.md and complete memory before edits; inspected untracked repository.
User explicitly authorized Candidate C production integration and bitstream
preparation, prohibited automatic hardware access/programming and further architectures.
No USB/JTAG/I²C hardware access or programmer command was executed.

Architecture: preserve original rtl/nco/rf_nco.sv, sine_lut_12b.svh and
rtl/chirp/rf_chirp_nco.sv source-identical. New rf_nco_mode.sv and
rf_chirp_nco_mode.sv wrappers select HIGH_PURITY=0/1 at elaboration; only one branch
synthesizes. New rf_nco_high_purity.sv implements CandidateC64/16/18, one16384x17
quarter ROM, explicit sign/reflection/peak; zeroDSP, dither OFF. Compact1 active-edge
stage, HP2 stages (admit atE, output atnext enablededge). Start acceptance emits
nothing; sample0 atnextedge compact, secondedge HP. Global enable pauses data and
pending markers. Separate HP sample_enable lets final one-shot sample drain with
no invented tail. Parameterized existing chirp_controller PHASE_WIDTH32/64 and
MARKER_DELAY0/1; defaults preserve compact numerical/timing behavior. True64-bit
unsigned tuning and signed step arithmetic; length/count stay32. busy/count/word
remain scheduler state, can precede final HP output byone enablededge.

Before-source hashes: reports/high_purity_integration/compact-before.json.
Final audit proves only chirp_controller.sv changed among preexisting protected
RTL/model/capture/decoder/evidence files. All compact reference files, original
NCO/LUT/composition, capture_i2c, RFC1 store/reader and physical CSV/BIN unchanged.
New model models/python/high_purity.py computes binary64 quarter sine independently;
full65536-grid direct fullwave trig test provides independent boundary/sign check.
New scripts/generate_high_purity_lut.py uses70-digit Decimal deterministic synthesis
constants; --check passed. ROM rtl/nco/high_purity_quarter.svh SHA256:
a3e1227bf9eb206344441ea1b520c47fbab3e8d825f0d1f94c412f7f198aff7c.

Actual verification:
- Pre-integration compact baseline162PASS in50.23s.
- HP model19PASS; production mode RTL4PASS (two tone/two chirp).
- HP tone177569cycles, fullgrid,ten10000-sample tones,12000random controlcycles;
  HP chirp106811cycles including10000demo and30000uninterrupted repeat samples.
- HP10000 I/Q/valid/start/end mismatch counts all0; phase/word/count/busy exact.
  Up/down,zero/extreme signedstep,length0/1/2/long/maxprefix,wrap,reset,pause,
  busyconfigignored,held/disabledstart,one-shot/repeat/restart/markerdrain checked.
- Compact production mode reproduces1024saved physical records withzero mismatches,
  no shift. Original physical BIT-EXACT evidence remains valid.
- RFC2 format+capture15PASS initially. Final correctedaddresscaptureRTL2PASS in32.30s.
  All5120payloadbytes through simulatedI²C, boundaries, signs, gaperror, freeze,
  NACK/wrongaddress/START/STOP, integrated1024modelcomparison pass.
- Final combined regression198PASS in102.47s; withtwo separately run finalHPcapture
  runners=200passing pytestcases/runners. Logs underreports/high_purity_integration/logs.
- Offline RFC2 CLI decode of simulated_rfc2.bin passed. These named simulated files
  are NOT physical evidence. All three2160pxpresentationPNGs visually reviewed.

Spectral analysis: analysis/high_purity_integration.py reran exactsame72coherentbins,
N=2^20complexsamples,rectangularFFT,allnoncarrierbins includingDC/negative searched,
no dither. Production modelFFT linked to exhaustive RTL amplitudegrid comparison.
Compact worst/median56.283594779/60.197499075dBc; HP92.407201070/96.273584494dBc.
OneFs/4tone spurunresolved; logfloorsentinel not performance. Boundarymax/RMSrandom
phase errorsrad: compact0.006209159274/0.003543725863;
HP0.0001011908754/0.00005538745076. Noanalog/RF/phase-noise guarantee.
100MHz2->20MHz10000sample demo HPstart368934881474191032,
step332074600786851; endpoint error+2.0913175705072895e-8Hz
(exact1506953125/72057594037927936). Compact endpoint-33.299438655376434Hz.

Lint: production Verilator--Wall clean. GenericYosys fourmemory-preserving
syntheses/check-assertPASS: compactNCO6cells,HPNCO30,compactchirp51,HPchirp83
including scope metadata, NOT gate/LUT counts. OneROM each, widths14/17,
depths1024/16384,two reads/nowrites; full logicalROMcontentauditPASS.
Physicalbankaudit verifies1X18 or16X9 EBRs, bothreadportsconnected,noROMduplication.
TargetLIFCL-40-9BG400C seed1 equivalentconstantFs/12 NCOharness:
compact50COMB/38FF/1EBR/0DSP,Fmax195.350662MHz,+4.881ns@100;
HP482COMB/117FF/16EBR/0DSP,Fmax124.208176MHz,+1.949ns@100.
HPsweep12/50/100PASS(slack75.282334/11.949/1.949ns);
125/150timingFAIL(slack-0.051/-1.384333ns,exit1); placement/routingcomplete,
zerooveruse/archfail. No timing relaxation; packedoffline allrouteartifacts.
Fullchirpharness100MHz alsoPASS:compact218COMB/106FF/1EBR/0DSP,
199.242874MHz,+4.981ns;HP632COMB/219FF/16EBR/0DSP,127.048660MHz,+2.129ns.
Constantcontrolharness metrics not fullyruntimeprogrammableFPGAinterface claims.

Prepared HPcapture: new fpga/lifcl40/high_purity_capture/{high_purity_capture_top.sv,
hp_capture_store.sv,hp_capture_sim.sv,build.sh,audit.py,transport_cocotb.py,
integration_cocotb.py,test_high_purity_capture.py,test_high_purity_format.py}.
Originaltransport unmodified. New capture/capture_format.py and read_capture_v2.py
support RFC1/RFC2, pure decoder delegatesRFC1 unchanged. RFC2header16bytes,
record5byteslittleendian:I[17:0],Q[35:18],valid36,start37,end38,reserved39zero.
1024x39RAM=39936bits=3EBR;wirepayload40960bits;image5136bytes. Exact bounded
reciprocalshift/add computes address/5; proof inRTL. Initial genericdividercost
2384COMB/25.563MHz motivated refinement, retainedmetricscapture_initial_division.json.
Finalwholecapture1045COMB/269FF/19EBR/0DSP,Fmax91.265862MHz,
+72.376334ns atactual12MHz; not a100MHzcapturewrapperclaim. ProductionNCO/chirp
100MHz acceptance measuredseparately. Attributedcore615COMB/215FF/16EBR,
remainder430COMB/54FF/3EBR. Strictlint,synth,P&R,Oxidepack/unpack/repack byteidentical,
pad/configpersistence/clockauditPASS. SDAtristateYosyswarning audited,ABCinformational
combinationalnetworkwarning retained. No suppressedVerilator warnings.
Prepared build/lifcl40/high_purity_capture.bit SHA256:
206f10e0fd0d69f60f4fae54c2ea8535497e5fe8818cf2dbf2cc27222277233e.
Native12MHz500kHz->2MHz10000sampleword768614336404564651,
step230607361657535,repeatOFF. D3ONdone/D4OFFerror;JP2shorted/JP1open.
ManualtemporarySRAMcommand NOT EXECUTED:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/high_purity_capture.bit
Futuremanualreader NOT EXECUTED:
sudo .venv/bin/python fpga/lifcl40/capture/read_capture_v2.py --url ftdi://ftdi:2232h:OWNER_SERIAL/2 --output reports/hardware_capture/high_purity_1024.csv

Othernewfiles: verification/pytest/test_high_purity_model.py,test_production_modes.py;
verification/cocotb/production_modes.py;fpga/lifcl40/production_modes/mode_top.sv,
chirp_mode_top.sv,build.py,build_chirp.py;analysis/high_purity_integration.py,
plot_high_purity_resources.py,audit_high_purity_integration.py;
docs/high_purity_nco.md;reports/milestone5_high_purity_integration.md.
UpdatedREADME.md,reports/README.md,thismemory. Metrics/logs/netlists/spectra/figures
underreports/high_purity_integration;capturebuildunderbuild/lifcl40/high_purity_capture.
Knowninitialissues: strictlint integerconditional width warnings fixedexplicitly;
cocotb generatedscopehandle lookup fixedwithoutRTLchange; combinedpytestbasename
collision fixeduniqueHPtestfilenames. No modelchangedtoforce anRTLmatch.
Tools unchangedVerilator5.032,Yosys0.52,nextpnr0.11.1-31,prjoxide0.1.
Finalchecks: allnew/updateddocumentlinksresolve; capturebuild bash-nPASS;
originalcompactcapturebitstreamSHA256unchanged; exhaustive8192-addressPython
check proves reciprocal quotient/remainder exact. Allbackgroundbuild/regression
commands completedexit0 except explicitly recorded125/150timingruns.
No physicalHPproof, mappedgatesimulation, full2^32-1run, analog/RF, multi-lane,
CandidateD,CPUor400MHzarchitecture added. Priorphysicalvalidation history retained.

## 2026-09-29 — Time versus frequency figure

User requested a graph of the performed chirp. Created reproducible offline
analysis/plot_captured_chirp_frequency.py and ran it successfully (then reran after
fixing a footer margin). Outputs in reports/hardware_verification/:
figures/fpga_chirp_frequency_vs_time.png (2160x1620, visually inspected) and
chirp_frequency_metrics.json. Top panel shows full configured 500000.000931 to
1999987.137504 Hz chirp,10000 samples/833.333333us sample slots, with captured
prefix shaded. Bottom panel shows actual physical I/Q adjacent phase-difference
estimate, unsmoothed, against tuning-word ramp for first1024 samples. Last captured
word653464.031406Hz; first-to-last capture span85.25us;1023 adjacent differences,
assigned to left sample per pre-increment phase contract. Estimate ripple RMS
4782.309196Hz is LUT/amplitude quantization, not hardware-model mismatch.
Revalidated CSV structure and exact I/Q/control comparison; zero mismatches.
CSV/BIN hashes checked against preserved manifest before plotting. No hardware,
RTL/model/evidence modifications or lint/synthesis/regression rerun. Existing
146-test result remains historical. Full uncaptured chirp is explicitly labelled
configured; digital frequency only, no analog/RF claim. Capture directory permission
issue persists; generated figure saved in writable sibling with other deliverables.

## Current status — 2026-09-29 — Milestone 4A.3c offline comparison

This supersedes the prior shutdown handoff's pending physical readback status.
The user reports manually loading capture_readback.bit, expected LEDs, successful
FT2232H channel-B I²C readback and saved 1024 samples. JP2 shorted, JP1 open;
native 12 MHz and chirp liveness physically proven. Hardware may be powered off.

Read AGENTS.md and complete PROJECT_MEMORY.md; inspected repository before edits.
Offline exact comparison of capture_1024.csv with unchanged independent ChirpModel:
1024 records; I/Q/valid/chirp_start/chirp_end mismatches all ZERO; no mismatched
records or first mismatch indices; maximum/RMS I and Q errors ZERO. Alignment
zero, reset phase zero, start acceptance emits no sample. Start word178956971,
step53692,length10000,repeat off,32/14/10-bit compact configuration. First record
8191,0,1,1,0; one start, all valid, all end zero. CSV structure passes all checks.
Existing pure raw decoder independently rerun on .bin: all1024 records equal CSV.
Physical provenance is user-reported; comparison is measured from disk evidence.

Evidence recorded before analysis, rechecked unchanged:
CSV22307bytes,1025lines including header,1024 data rows;
SHA256 838cea308f4670e01a06aa13fcae285304edb8e953b948e3c67764cd3843ff76.
BIN4112bytes;
SHA256 01588b97134f0fd15e7bb73dc4164e59adc20ae0d983de08ec3899d860910d8c.

Created analysis/plot_hardware_verification.py, analysis/test_hardware_verification.py,
reports/milestone4a3c_hardware_comparison.md. Script regenerates reference and all
statistics, validates before comparing, pins evidence hashes, writes full comparison
CSV/JSON and three presentation PNGs. No hardware API invoked; decoder import is pure.
Run: .venv/bin/python -m pytest -q analysis/test_hardware_verification.py
fpga/lifcl40/capture/test_format.py verification/pytest/test_chirp.py
verification/pytest/test_nco.py verification/pytest/test_nco_lut.py:
146 passed in1.20s. Fault injection verifies malformed input rejection, per-field
mismatch detection, no silent realignment, bounded reporting, manifest tampering,
raw/CSV disagreement. Twelve RTL/capture/model/decoder source hashes unchanged.
No source model/RTL/decoder edit, synthesis/lint/build or hardware operation.

ARTIFACT GENERATION COMPLETE; REQUESTED DIRECTORY PLACEMENT PENDING.
User reported directory chmod done, but this workspace still sees nobody:nogroup
mode755 and no write ACL. Default and approved escalated retries failed before
output generation. Asked user for terminal stat output to resolve discrepancy.
Added optional --output-dir for derived artifacts; inputs remain fixed/immutable.
Executed .venv/bin/python analysis/plot_hardware_verification.py --output-dir
reports/hardware_verification successfully. Created there: evidence_manifest.json,
capture_1024_comparison.csv, comparison_results.json and figures/fpga_vs_python_iq.png,
figures/fpga_python_error.png, figures/physical_verification_summary.png.
All displayed statistics computed each run. All three PNGs visually inspected:
2160x1224,2160x1224,2160x1620 respectively; readable and unclipped. Numerical result
remains exact PASS with raw/CSV cross-check PASS. Artifact audit independently
checks all1024 CSV records, evidence/source hashes and PNG dimensions; saved
artifact_audit.json. Reran same offline suite after output option:146 passed in1.14s,
saved pytest.log. Twelve protected source hashes and original evidence unchanged.
Updated README.md, reports/README.md and milestone report with working artifact
links and accurate staging status. No RTL/capture/model/decoder edits or hardware.
Next step: resolve directory permission visibility, run script without --output-dir
to write required reports/hardware_capture destinations, then update artifact links.
No further hardware, full-chirp, spectrum or RF work authorized by this milestone.

## Current status / shutdown handoff — 2026-09-28

This summary supersedes historical pending physical statuses below; prior history is retained.

- Physical SRAM programming, static A/B LEDs, native 12 MHz clock, sequential LEDs and chirp-liveness activity passed according to the user's observations. **JP2 must be shorted; JP1 remains open.**
- Milestone 4A.3a: readback architecture selected and prototype prepared. FT2232H channel B MPSSE I²C, F20/SCL and E20/SDA, captures 1024 complex samples into frozen RAM.
- Ready artifact: `build/lifcl40/capture_readback.bit`. SHA256 rechecked at shutdown handoff: `16b03150a1ddfea42d373e377abdd2eec3bbaeb8c0243236d3f4aa12b493f67e`.
- Prior completed checks: Python/parser/cocotb tests, lint, synthesis, placement, routing, packing and bitstream audit PASS. 349 COMB / 155 FF / 3 EBR / 0 DSP; routed Fmax 198.93 MHz, internal setup slack +78.31 ns at 12 MHz.
- **Capture bitstream has not been programmed by the agent. Hardware I²C readback and physical sample comparison are untested.** Production DSP RTL is unchanged.
- Resume from `reports/milestone4a3a_capture_readback_architecture.md`: manually load the capture image, install PyFtdi if needed, then manually run the reader. Expected status: D3 ON (done), D4 OFF (no error). Exact commands and limitations are in that report.
- FPGA SRAM configuration and capture RAM are lost if board power is removed. Disk bitstreams/logs survive PC shutdown. After restart, restore normal board power/USB, retain JP2, and manually reload the intended SRAM image; USB bus/device numbers can change, so use serial OWNER_SERIAL.
- No automatic programming, host readback, or next-milestone work is authorized by this handoff. No build is pending from this session.

Shutdown documentation update: changed PROJECT_MEMORY.md, README.md, reports/README.md and the Milestone 4A.3a report. Checked bitstream existence/hash and documentation links; no RTL changes or regression/build rerun for this documentation-only update. Files remain in the local working tree; no commit was created.

Milestone 4A.2d — native clock test PREPARED — 2026-09-28

Static A/B LED proof physically passed before this milestone.
User reports A/B produce visibly different states, proving the tested FPGA
configuration/top/LED mapping/polarity/output path. Nativeclock remains NOT
PHYSICALLY PASSED; needs user's manual loading and observed blinking.
Read AGENTS.md and complete PROJECT_MEMORY.md before changes; inspected repo.

Rechecked official board guide Tables2.1/5.1, FiguresA.3/A.6/A.7 and BOM115.
Native12MHz is U1 FT2232HL oscillator with passiveX1 TXC7M-12.000MAAJ-T crystal;
FT_OSCO branches throughJP2 toL13. No standaloneoscillatormodule orbuffer/mux
onthispath. JP2 must beinstalled; JP1 mustbeopen (short resetsFTDI). Poweralone
is not a guaranteeofclockdelivery. U1 V3P3/filteredanalog/local1.8V supplies;
FPGA bank1=3.3V. U4/U5 125/200MHz alternatepaths atC12/C11 withJ13/resistors
notused. No guaranteeofOSCOinallUSBpowerstates; no diagnosedUSBsuspendcause.
Operator checksjumpers withpoweroff; keepnormalpower/USB duringtest. No physical
settings,FTDIEEPROM,drivers orpowerconfiguration changed.

Created fpga/lifcl40/native_clock_test_top.sv,native_clock_test.pdc,
native_clock_check.cpp,build_native_clock.sh,audit_native_clock.py;
reports/milestone4a2d_native_clock.md,reports/native_clock/evidence.
One24-bitfree-runningcounter,initialzero,explicit24'd1 increment, invertedbits
23/22 driveactive-lowD3/D4. Noresetlogic,NCO/chirp/ROM/DSP/PLL/OSC orproductionIP.
D3 full divide16777216 =0.7152557373Hz (0.699051s perstate); D4 divide8388608
=1.4305114746Hz (0.349525s perstate). Binaryapproximations, notexact1/2Hz.
Noedges meansstaticstate. ProductionfourfileSHA256checksallunchanged.

Executed buildscript: strictlintPASS; VerilatorC++simulation16,777,232edges
PASS,everyinternalcount/LED,wrap,polarity,fallingedge andstoppedclockhold.
No accelerateddivider. Yosys synth_nexus/check-assertPASS; nextpnrplace/route/
timingPASS. DedicatedPDC create_clock83.33333333333333ns plus --freq12;
actualnextpnrlog constrains clk_12mhz to12.00MHz. Recognizedroutedclock:
clk_12mhz_IB_I_O$glb_clk. PinsL13(X87/Y17/PIOA),E17(X87/Y3/PIOB),F13(X87/Y4/PIOA),
allLVCMOS33 confirmedlog androutedJSON. 29COMB,24FF,1DCC,3I/O,0EBR/DSP/PLL/OSC.
RoutedFmax573.394531MHz; setupslack+81.589333ns at12MHz. AuditPASS.
Oxidepack/unpack/repackPASS,byte-identicalcmp. BuildscriptsyntaxPASS.
DSPregressionnotrerun; existingimagespreserved. Timingisestimate, notphysicalproof.

Bitstream build/lifcl40/native_clock_test.bit
SHA2561d338cf32d1cc3b2525ab43f92fb7effd171ecb002b9ee4f5b7fc5898256d654
Logs/netlists/FASM/simulation/timing/analysis/hash inbuild/lifcl40/native_clock_test/;
console/sourcehashes inreports/native_clock/. OfficialFTDI webPDFopen returned403;
indexedofficialdatasheet extractsconfirmedpinroles, notcontinuousOSCOguarantee.

Prepared command NOT EXECUTED, fromrepositoryroot:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/native_clock_test.bit

Nextstep user manuallyloadsafterjumperchecks and observesvisibleblinking.
StatusPREPARED only; noautomaticprogramming orNCO/chirphardwarevalidation.

Milestone 4A.2c — static A/B LED images READY — 2026-09-28

User reports prior static LED result was ambiguous; SRAM loading succeeds but
chirp and counter-only images showed no visible LED activity. Cause unresolved.
Read AGENTS.md and PROJECT_MEMORY.md completely before changes; inspected repo
and existing constraints. Created fpga/lifcl40/led_ab_top.sv, build_led_ab.sh,
audit_led_ab.py and reports/milestone4a2c_led_ab.md; updated this memory.

One board-only top, two output constants: SWAP=0 (A) led0=0/led1=1;
SWAP=1 (B) led0=1/led1=0. No input/clock/reset/counter/sequential/DSP logic.
Reused unchanged static_led.pdc, explicit E17/F13 LVCMOS33, active-low bank1.
Both actual nextpnr logs and routed JSON verify led0 E17 X87/Y3/PIOB and
led1 F13 X87/Y4/PIOA. Executed commands/PDC selection recorded by shelltrace.
Both full Yosys synth_nexus/check-assert, nextpnr placement/routing, Oxide
pack/unpack/repack PASS; repacked images byte-identical. Strict lint PASS both.
Initial B lint rejected unsized SWAP override; fixed command to one-bit literal,
retained initial-B-lint.log. No warning suppression. Final build script syntaxPASS.

Audit checks correct top, two retained output buffers and opposite VLO/VHI
connections, routed constant drivers/enables, pins, unpacked output I/O modes,
no clocks and distinct images. Both use1 OXIDE_COMB,2SEIO33_CORE,zeroFF/EBR/DSP/
PLL/OSC/clockbuffers. Emptyfmax/criticalpaths: timingN/A. No physical results yet.
Build/audit logs and netlists in build/lifcl40/led_ab/{A,B}/ and parent;
reports/led_ab/ holds consolelog,initiallint and production sourcehashes.
All four production sourcehashes unchanged; previous images/constraints retained.
No DSP regression rerun for this constant-output-only task.

A: build/lifcl40/led_ab_A.bit, expectedD3ON/D4OFF.
SHA25639f7046b9eb6577278676ae23f950298e5c90f9ed1d63fadc6c33b808db929b6
B: build/lifcl40/led_ab_B.bit, expectedD3OFF/D4ON.
SHA256442ad668cae24b1e03a93e30e97febf8fac6f4e2287d9545490ba613cb03851b
Images differ by198bytes. A independently rebuilt reproduces previous static
imagehash. The only functional configuration difference is which output islow.

Manual commands prepared NOT EXECUTED, from repository root:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/led_ab_A.bit
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/led_ab_B.bit

Nextstep user manuallyloadsA, observesD3/D4, thenloadsB and observesroleswap.
No automatic programming/hardwareaccess/nextmilestone. Offline audit does not
provephysicalI/O release orvoltage. Stop after this preparation.

Milestone 4A.2b — static clockless LED bitstream READY — 2026-09-28

User reports both chirp-liveness and minimal divider images were successfully
SRAM-loaded through openFPGALoader, but neither produced visible LED activity.
The cause is unresolved. This step isolates static configuration/I/O from clock.
Read AGENTS.md and the complete memory before changes; inspected repository
and current constraints. Re-viewed official FPGA-EB-02028-1.7 Figure A.7 page37:
LED0 E17/D3 and LED1 F13/D4, active-low, anodes via2k toVCCIO1, bank1=3.3V.

Created fpga/lifcl40/static_led_top.sv with only outputs led0=0,led1=1.
No input,clock,reset,sequential logic,counter,NCO,chirp,ROM,PLL,oscillator,DSP.
Created dedicated static_led.pdc, build_static_led.sh, audit_static_led.py;
reports/milestone4a2b_static_led.md and reports/static_led/ logs/sourcehashes.
Updated this memory. All four production RTL/header SHA256 checks unchanged.

Executed build script: strictVerilator lintPASS; Yosys synth_nexus with top
static_led_top andcheck-assert PASS; nextpnrplacement/routingPASS; Oxidepacking
PASS. Shelltrace proves --pdc fpga/lifcl40/static_led.pdc consumed. Actual
nextpnrlog and routedJSON confirm led0 E17 X87/Y3/PIOB; led1 F13 X87/Y4/PIOA,
bothLVCMOS33. Outputs survive: synth2OB+VLO+VHI; routed2SEIO33_CORE+1OXIDE_COMB
constant-zero LUT; LED1 I/Oinputmux constant1; bothTMUX0. 0FF/EBR/DSP/PLL/OSC/
clockbuffers. TimingJSON emptyfmax/criticalpaths: no clock expected, FmaxN/A.
Offline auditPASS including exactconstantdrivers, ports, pinattrs, resourcecounts
and unpackedFASM outputLVCMOS33 andTMUXfeatures at both physicalI/Otiles.
Unpack/repack byte-identicalcmpPASS. No clocked simulation orDSPregression run.

Image: build/lifcl40/static_led.bit (binaryNexus .bit).
SHA25639f7046b9eb6577278676ae23f950298e5c90f9ed1d63fadc6c33b808db929b6
Artifacts in build/lifcl40/static_led/: lint,yosys,nextpnr logs,synth/routedJSON,
routed/unpackedFASM,timingJSON,auditJSON/log,repackedbit,bitstreamhash.
Existing images/constraints preserved. Buildscript bash -nPASS.

Prepared manualcommand NOT EXECUTED, from repositoryroot:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/static_led.bit

Expected D3 continuouslyON andD4 continuouslyOFF, independent ofnativeclock.
Nextstep user manuallyloads and reportsphysicalresult. Offlinevalidation does
not proveactualpinvoltages/configurationrelease. No programmer invocation,
USB access,FPGAwrite or automaticnextmilestone performed. Stop here.

Milestone 4A.2a — LED/native clock sanity bitstream READY — 2026-09-28

User reports physical programming of the prior chirp liveness image succeeded:
Lattice CrossLink-NX Eval Board, FT2232H VID:PID0403:6010, serialOWNER_SERIAL;
SRAM load reached100%, command completed, no reported errors. Neither expected
LED blink was observed. This supersedes earlier “not yet programmed” status
for that user operation; it does not establish working user logic or clock.
No programmer command was executed by the agent during this debug task.

Read AGENTS.md and PROJECT_MEMORY.md completely before changes; inspected
repository status and existing physical constraints/build flow. Rechecked
Lattice guide FPGA-EB-02028-1.7 Tables5.1/7.3 and visually inspected schematic
FigureA.7 page37: native12MHz L13; LED0 E17/D3; LED1 F13/D4. LEDs active-low,
anodes via2k R174/R175 toVCCIO1, cathodes atFPGA. Existing physical.pdc agrees.
Routed JSON confirms allthree LOC andLVCMOS33. Clock requiresJP2 installed,
JP1 removed; actual clock/jumpers are not measured by this build.

Created fpga/lifcl40/led_sanity_top.sv,led_sanity.pdc,led_sanity_check.cpp,
build_led_sanity.sh; reports/milestone4a2a_led_sanity.md and reports/led_sanity/
evidence. Updated this memory. No NCO/chirp/reusable RTL edits or instantiation.
Counter-only top: initialized22-bit modulo3000000 divider plus2-bit blinkphase;
noreset,ROM,PLL,DSP. LED0 invertedphasebit1 gives1Hz (0.5s perstate); LED1
invertedphasebit0 gives2Hz (0.25s perstate). Both initiallyoff.

Executed bash fpga/lifcl40/build_led_sanity.sh successfully: strictVerilator
lintPASS; C++ Verilator simulation24,000,000 edges (2nominalseconds) PASS,
initialoff and everyoutputedge checked,zero mismatches,no acceleratedcounters.
Yosys synth_nexus/check-assert PASS; nextpnr LIFCL-40-9BG400C seed1 at12MHz
placement/routing PASS,iteration17 zerooveruse/archfail. 58 OXIDE_COMB,24FF,
0EBR,0DSP,0PLL,3I/O,1DCC. RoutedFmax364.830353MHz, derivedsetupslack+80.592333ns.
ProjectOxide pack/unpack/repack PASS and byte-identicalcmp. Final binarybitstream:
build/lifcl40/led_sanity.bit
SHA25626ada9d64709fb321cd06410589a26fbd72359dfb745425f6c2efd9eac7eacf4
Logs/netlists/FASM/timing/analysis/hash underbuild/lifcl40/led_sanity/;
console/sourcehashes underreports/led_sanity/. Allfour production sourcehashes
unchanged. ExistingDSP regression not rerun because noDSP used/changed.
Previous chirp image retained. bash -n buildscriptPASS.

Documentation download initially failed sandboxDNS; approvedhostretry succeeded.
One ad-hoc routedJSON inspection assumed modulename led_sanity_top and raised
KeyError; corrected inspection used nextpnr's top module and verifiedpinattrs.
These were tooling/inspection issues; no lint/simulation/build failure occurred.

Prepared manual command, NOT EXECUTED, from repository root:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/led_sanity.bit

Nextstep: user manually loads sanityimage and reportsD3/D4 behavior. No automatic
programming or furthermilestone. Missingblink cause unresolved; documentedpin
mapping and functionalbuild do not provephysicalclock/configuration execution.
A polarity inversion alone would not eliminate continuousblinking.

Milestone 4A.1 — physical bitstream/preflight READY — 2026-09-27

Read AGENTS.md and the complete PROJECT_MEMORY.md before changes. Inspected
existing target flow and Milestone 2.5/3 reports. This resolves the historical
2026-09-26 missing-USB blocker below. Milestone 3.5 experimental cores remain
separate. Production NCO, sine header, controller and integrated chirp hashes
all unchanged (sha256sum -c passed). No FPGA/JTAG configuration or flash write,
programming command, JTAG scan, or automatic Milestone 4A.2 work performed.

Created fpga/lifcl40/{physical_top.sv,physical.pdc,physical_top_cocotb.py,
test_physical_top.py,synth_physical.ys,build_physical.sh,audit_physical.py,
openfpgaloader_local.sh}. Updated docs/lifcl40_manual_programming.md,
reports/milestone4a1_programming_preflight.md, reports/README.md and this memory.
New logs/evidence: reports/lifcl40_preflight/. Artifacts: build/lifcl40/.
Existing chirp_top.sv and production RTL are untouched. Existing fast XOR LED
was unsuitable for human liveness, so a separate physical harness was added.

Physical harness: native 12 MHz L13, no PLL, four-clock startup reset;
active-low LED0 E17/D3 1 Hz (6,000,000 clocks per toggle), LED1 F13/D4 2 Hz
(300 completed valid chirps per toggle). Internal kept parity retains actual
I/Q datapath; no I/Q pin output. Pins/LED polarity and 12 V supply, mini USB-B
J2, JP1 open and JP2 short confirmed from Lattice FPGA-EB-02028-1.7 and Oxide
EVN constraints. Operator must still verify actual board marking/jumpers.

Conservative phase-continuous repeat chirp: Fs=12 MHz, requested 500 kHz->2 MHz,
N=10000, duration833.333333 us; first-to-last interval833.25 us.
Start increment178956971 (0x0AAAAAAB), signed step+53692 (0x0000D1BC), final
increment715823279. Quantized start500000.000931323 Hz, final1999987.137503922 Hz;
endpoint error-12.862496078 Hz. No production numerical behavior changed.

Executed existing pytest verification/pytest plus both existing target-wrapper
tests:128 passed in44.64s, includes exact10000-sample chirp zero mismatches.
New physical-wrapper cocotb pytest:2 passed in23.02s; default/accelerated LED
parameters,40002 exact samples each. Default terminal-counter tests use state
injection; accelerated counters verify natural transitions. Strict Verilator
--lint-only --Wall production and physical top passed. All regressions passed
before packing. No regression failure encountered.

Executed bash fpga/lifcl40/build_physical.sh: Yosys0.52 synth_nexus/check-assert
PASS; nextpnr-nexus LIFCL-40-9BG400C seed1 at12MHz placement/routing/timing PASS,
final28 routing iterations,zero overuse/archfail. 259 OXIDE_COMB,138 OXIDE_FF,
1 EBR,0 DSP,3 user I/O,1 DCC. Routed Fmax196.927917 MHz; register setup slack
+78.255333 ns at12MHz, calculated83.333333-5.078ns. No external synchronous
I/O timing claim. ROM audit verified both read ports, retained EBR and1024
initialization words with zero mismatch against Python.

Project Oxide0.1 pack/unpack/repack PASS and byte-identical cmp. Bitstream
build/lifcl40/chirp_liveness.bit is810415 bytes, binary packed Nexus .bit;
decoded IDCODE0x110F1043. SHA256:
0e78c3d694acebb1eaa53353b42cccdaec775a1fbb9776e56dfdcf1958876700
build/lifcl40/analysis.json and timing.json contain machine-readable results;
yosys.log,nextpnr.log,physical-{coarse,synth,routed}.json,physical.fasm,
unpacked.fasm,repacked.bit,bitstream.sha256 retained.

Host read-only lsusb detects0403:6010 FT2232H, Lattice CrossLink-NX Eval Board,
serialOWNER_SERIAL, bus001/device005 (may change). JTAG is FTDIport0/A. USB node
root:root0664,no extraACL; current userplugdev but nodegrouproot. Unprivileged
loader --scan-usb reports Access denied(-3), despite process exit0. lsusb -v
cached descriptors readable but device-open warning. Enumeration PASS; nonroot
loaderopening failedpermissions. Prepared manualcommand uses sudo; no udev or
system permission modification made. Privileged loader opening/JTAG ID not tested.

System loader initially absent. Downloaded Ubuntu openfpgaloader0.13.1-1,
libgpiod3 2.2.1-3build1,libhidapi-libusb0 0.15.0-2 to build/lifcl40/tools and
extracted locally; no system installation. Initial sandbox DNS failure fixed
by approved host download; initial missinglibrary errors fixed by local libs.
Launcher sets local LD_LIBRARY_PATH. --Version/--help/--list-boards PASS;
installed board list/source confirm crosslinknx_evn FT2232 profile,1MHzJTAG,
Nexus .bit SRAM support,serialselection and prewrite deviceID check.

Exact prepared manual command (NOT EXECUTED), from project root:
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/chirp_liveness.bit

Manual guide describes12V andJ2 hookup,USB/hashchecks,sudo requirement,
expected loading/DONE output,LED0heartbeat/LED1completion,temporarySRAM versus
unchanged externalflash,recovery,powercycle and retry. Local package contains
optional99-openfpgaloader.rules but it was not installed. Actual boardclock,
JTAGdeviceID,successfulconfiguration andLED behavior remain physically untested.
LEDs prove liveness only, not analog or samplewise hardware fidelity. Offline
pack roundtrip is not a hardware programming result. All requested preflight
acceptance checks PASS; FPGAactuallyprogrammed NO intentionally.

Next step: user personally supervises and executes the manual temporary SRAM
load in a separate milestone. Stop here; do not automatically start4A.2.

Milestone 3.5 — high-spectral-purity architecture study COMPLETE — 2026-09-26

Read AGENTS.md and this memory completely before changes; inspected repository
state and prior models/verification/implementation flows. User intentionally
postpones physical programming to study deterministic digital NCO quality.
Milestone 4A.1 remains blocked historically; no USB/programming actions performed
in this study. All production NCO/header/chirp source SHA-256 hashes unchanged.
No production migration, bitstream pack, FPGA programming, lanes, CPU or RF added.

Created analysis/high_purity_nco/{model,study,supplement,plots,report,test_model}.py
and README.md; experiments/high_purity_nco/{hp_nco.sv,quarter_14.svh,
quarter_16.svh,generate_rom.py,cocotb_nco.py,test_rtl.py,generic.py};
fpga/lifcl40/high_purity/{hp_top.sv,run.py,audit.py};
reports/milestone3_5_high_purity_nco.md; reports/high_purity_nco/ numerical JSON,
full FFT NPZ, source hashes, logs, ROM audit, generic netlists and A/B/C
synthesized/routed JSON/FASM/timing; seven PNGs in reports/plots/high_purity_nco/.
Modified README.md, reports/README.md and this memory. No dependencies installed.

Candidates: A 32-bit phase/10-bit address/14-bit signed IQ, original full ROM;
B 64/14/18 quarter ROM; C 64/16/18 quarter ROM; D numerical-only 64/16/18,
1024x18 coarse full ROM plus six fraction bits, integer linear interpolation.
B/C store positive 17-bit magnitudes at depth 4096/16384, exact peak bypass,
reflected addresses and signed reconstruction. Shared dual-read logical ROM,
no separate I/Q copies. Prototype adds a second enabled-edge pipeline stage;
reset clears pipeline, enable stalls it, sample_valid low when disabled.
It is not drop-in compatible with current chirp marker latency.

Method: 72 prespecified coherent complex-tone words, N=2^20 samples each,
rectangular FFT, all noncarrier bins including DC/negative searched. Test grid
covers aligned and half-address-step classes, low/mid/Nyquist and seeded random
bins. Supplemental 24 full-width odd words use carrier-fitted Hann residual
diagnostics, not exact SFDR; low-frequency/near-aligned finite-record limits
documented. Full phase grid, every upper-bin boundary, and 2^20 random phases.
Independent binary64 models do not read RTL; ROM generation uses 70-digit Decimal.
No absolute RF phase-noise dBc/Hz claim. No AN5001 found; exact document pending.
Public ADI AN-1396 used for trailing-zero study; prior TI notes give no SFDR spec.

Measured worst/median SFDR dBc:
A 56.283595 / 60.197499; B 80.366001 / 84.284381;
C 92.407201 / 96.273584; D 92.407201 / 96.273584.
Best resolved: A 102.35245, B 134.37583, C 140.07774, D 123.03314 dBc.
Fs/4 has no resolved spur; JSON's 360 dB log-floor sentinel is NOT performance.
Half-address-step classes explain worst SFDR (~6.02P-3.92 rather than 6.02P).
C improves measured worst over A by 36.123606 dB.
Max output phase error (boundary) / RMS (random uniform) radians:
A 0.006209159 / 0.003543726; B 0.000388552 / 0.000221417;
C 0.000101191 / 0.00005538745; D 0.000104573 / 0.00005541910.
Amplitude 14/16/18-bit sweep: phase truncation dominates A; at phase P=16,
14-bit amplitude worst 87.906 dBc, 16/18-bit both 92.407 dBc. Eighteen bits
reduces amplitude error fourfold versus sixteen but does not fix phase limit.

Frequency resolution Fs/2^N at 100 MHz: 32-bit 0.0232830644 Hz, 64-bit
5.42101086e-12 Hz; at 200 MHz: 0.0465661287 / 1.08420217e-11 Hz.
Also recorded 12/800 MHz values. 64-bit helps slope/endpoints only if controller
start/step arithmetic widens too; does not fix phase-address truncation alone.
100 MHz 2->20 MHz, 10000-sample chirp endpoint errors: A -33.2994387 Hz;
64-bit +2.09131757e-8 Hz. Numerical 800 MS/s 8->392 MHz, 65536 samples:
A +2929.56084 Hz; 64-bit +7.95767965e-7 Hz. No hardware bandwidth claim.
Dechirped phase/radial and local 512-sample diagnostics saved, not tone SFDR.

Dither: PCG64, seeds 3501/3502/3503, uniform one address-bin addition at mapper
only. Representative A/C peak-bin SFDR rises to 100.10/136.70 dBc but integrated
error power increases ~3 dB. Peak-bin results depend on FFT length; not discrete
line identification or RF noise density. Recommend optional future, default OFF.
Transparent tuning-word snap-to-phase-grid experiment improves some tones but
detunes and worsens FMCW residuals: rejected for general chirps. More elaborate
modified accumulators remain research, no speculative proprietary method added.

Actual verification results:
- Existing full regression: 128 passed in 44.33s, includes original exact chirp.
- Numerical model tests: 11 passed in 1.02s, independent baseline and full grids,
  FFT known-spur calibration, dither reproducibility, interpolation knot/bounds.
- Experimental RTL cocotb runners: 2 passed in 36.18s, exact IQ/valid zero
  mismatches. Each: entire phase-address grid, 12000 random control cycles,
  six 10000-sample tones, 10000-sample chirp/flush, reset/stall/wrap tests.
  Final stronger run checks full internal 64-bit phase every cycle too:
  2 passed in 21.25s, no IQ/valid/phase mismatches. Final artifact/XML/link/tool
  audits saved in final-audit.json and tool-versions.json. All seven plots viewed.
- Strict Verilator --Wall lint passes both experimental core/wrapper variants
  and production NCO/chirp. Initial wrapper filename warning fixed by rename.
- Generic memory-preserving synthesis passes both runtime-programmable cores:
  28 word-level cells, one 4096x17 or 16384x17 dual-read ROM, check -assert clear.
  Initial begin:coarse range excluded process lowering; corrected to begin:fine.
  Failure log preserved. No generic flattened gate-count claim for B/C.
- Target Yosys synth_nexus and nextpnr at LIFCL-40-9BG400C, seed 1, 100 MHz
  PASS for A/B/C, no timing relaxation. Zero final overuse/archfail.
- Logical ROM audit exact 1024/4096/16384 words, two reads/no writes. Physical
  bank count/mode/port audit passes; no B/C physical INITVAL decode or gate sim.
- SHA-256 confirms four production sources unchanged. Numerical plots viewed.

Equivalent NCO-only constant Fs/12 harness results (not full chirp system):
A: 50 OXIDE_COMB, 38 FF, 1 EBR X18, 0 DSP, 195.350662 MHz, +4.881 ns @100.
B: 236 OXIDE_COMB, 113 FF, 4 EBR X9, 0 DSP, 158.403290 MHz, +3.687 ns @100.
C: 482 OXIDE_COMB, 117 FF, 16 EBR X9, 0 DSP, 130.924332 MHz, +2.362 ns @100.
Slack derived from reported routed Fmax. Both physical read ports used; EBR
banking supplies one ROM, no whole-ROM I/Q duplication. B/C critical path EBR
through selection/sign reconstruction to output FF. Extra pipeline or other
optimization not attempted. Full chirp 202/106/1/0/~215 MHz is prior, separate
scope. Constant increment/enable specialize target hardware; full programmable
target timing is not measured. Target ABC informational warning retained.
Tool versions: Verilator 5.032, Yosys 0.52, nextpnr 0.11.1-31-g3edea68e,
Python 3.14.4, NumPy 2.5.3, SciPy 1.18.1, Matplotlib 3.11.2, cocotb 2.1.0.

Scaling estimates only: C 2/4/8 lanes =32/64/128 EBRs, out of84. Eight simple
replicas cannot fit. Four use76.2% and at current Fmax only~523.7 MS/s gross;
800 MS/s needs new timing/architecture work. B =8/16/32 EBRs; A =2/4/8.
D potentially2 EBR/lane plus two multipliers, UNMAPPED estimate; future study.

Recommendation: KEEP CURRENT NCO AS COMPACT MODE AND ADD HIGH-PURITY MODE.
A remains production; C recommended high-purity candidate, B verified smaller
intermediate, D research. Proposed test-suite gates compact>=55 dBc, C>90 dBc;
not universal/RF guarantees, >100 dBc across words unsupported. No replacement
needed before physical liveness validation. Next milestone only after review:
separate C integration with latency/markers, 64-bit chirp model/control and full
regression; D implementation study if multi-lane efficiency becomes priority.
Open: AN5001 document, actual RF requirements, high-purity timing optimization,
output width/interface, dither/repeat policy, future lanes. Stop after study.

Milestone 4A.1 — physical programming preflight BLOCKED — 2026-09-26

Read AGENTS.md and PROJECT_MEMORY.md completely before changes; inspected
repository state, existing FPGA wrapper/constraints/implementation scripts,
and complete Milestone 2.5/3 reports. Milestone 3 remains complete and validated.
Milestone 4A.1 is NOT complete. User explicitly requires stopping if the
open-source programming path cannot be confirmed, and prohibits programming.

Read-only host lsusb (approved outside sandbox) succeeded, but listed only
Linux root hubs, Microdia webcam 0c45:6a1b, Dell receiver 413c:4503,
MediaTek Bluetooth 0489:e0c8 and Goodix 27c6:639c. No board programming
interface detected. Initial sandbox lsusb failed libusb initialization (-99);
host retry resolves that sandbox uncertainty. openFPGALoader absent from PATH;
prjoxide and nextpnr-nexus found in user tool directories. No tool installed.
USB programmer VID/PID, board permissions/udev and exact programming command
remain unconfirmed. Do not guess a command or claim readiness.

Existing chirp_top uses fast I/Q/control XOR signature on LED0 E17, not a
human-visible heartbeat. Native clock L13 at 12 MHz and existing constraints
retained. A slow liveness wrapper and conservative physical chirp still need
implementation/verification. No numerical RTL behavior changed.

Created reports/milestone4a1_programming_preflight.md and
docs/lifcl40_manual_programming.md (explicitly incomplete blocker notice).
Modified only this memory otherwise. Documentation read back.
Tests, exact comparison, lint, synthesis, placement, routing and packing NOT
rerun in this attempt: stopped at explicit programming-path blocker.
No new bitstream, resource counts, Fmax/slack or expected LED cadence available.
Prior Milestone 3 results are historical, not new physical-build evidence.
No FPGA programming, flash writing or JTAG configuration write executed.

Next step: user makes the board programming USB interface visible to Ubuntu;
resume Milestone 4A.1 read-only identification and programmer support/permissions
checks, then wrapper/chirp verification, full regression, build/pack and exact
manual procedure. Do not proceed to Milestone 4A.2 or program automatically.
This entry is the latest status; previous milestone history is retained below.

Milestone 3 — linear FMCW chirp results — 2026-09-23

Read AGENTS.md and this memory completely and inspected repository state before
changes. All files remain untracked; no commits created. Milestone 3 COMPLETE
through verification, generic synthesis and target implementation analysis.
No FPGA programming or physical validation performed. This is the latest entry;
prior milestones and their decisions below are retained as history.

Created:
- models/python/chirp.py: independent cycle model and rational frequency helper.
- verification/pytest/test_chirp.py: 30 mathematical/control Python tests.
- rtl/chirp/chirp_controller.sv: portable scheduler; rf_chirp_nco.sv: composition.
- verification/cocotb/chirp_cocotb.py: standalone/controller-composition checks.
- verification/cocotb/chirp_inspect.py and verification/pytest/test_rf_chirp_nco.py:
  regression and short FST runners.
- scripts/analyze_chirp.py: plots/metrics from actual verified RTL I/Q CSV.
- scripts/synth_chirp.ys and scripts/synth_lifcl40_chirp.ys.
- fpga/lifcl40/chirp_top.sv, run_chirp_impl.sh, analyze_chirp_impl.py,
  chirp_top_cocotb.py and test_chirp_top.py.
- docs/chirp_architecture.md, reports/milestone3.md.
- reports/chirp/: demo CSV/config JSON, generic and target JSON/statistics,
  routed JSON/FASM and timing JSON at 12/50/100/150/200 MHz, exit codes,
  implementation_analysis.json. No bitstream packed.
- reports/plots/chirp_frequency_vs_time.png and chirp_spectrogram.png.
- waveforms/rf_chirp_nco.fst and rf_chirp_nco.gtkw.
- reports/logs/m3-*: baseline/final tests, lint, synthesis, routing, analysis,
  tools, XML audit, source hashes and waveform-path checks.
Modified README.md, reports/README.md, waveforms/README.md, requirements-dev.txt
(record already-installed SciPy/Matplotlib plotting dependencies), this memory.
No NCO implementation/model/test rewrite. SHA-256 confirms rf_nco.sv, LUT header,
models/python/nco.py, original 45-test file and fixed-tone RTL runner unchanged.
Milestone 2.5 wrapper/constraints/scripts/reports remain separate and unchanged.

Numerical/control decisions:
- Fixed initial chirp widths: 32-bit unsigned phase/start word, signed 32-bit
  step, unsigned 32-bit length/count; existing 14-bit I/Q, 1024-entry LUT.
- W[k]=(start+k*step) mod 2^32; sample k uses P[k], then P advances by W[k].
  Explicit $unsigned(step_word) and 32-bit truncation implement signed-step
  modular addition in RTL. No saturation, multipliers or runtime division.
- Start accepted only idle AND enabled AND length nonzero; config latched.
  Acceptance edge emits nothing; first following enabled edge emits sample 0.
  Model/test explicitly distinguish pre-edge scheduling and post-edge outputs.
- Enable pauses phase, I/Q, index and word; valid/start/end markers clear.
  Starts while disabled are not queued. Starts/config changes while busy ignored.
- Start is a level command normally pulsed; held high re-arms a finished
  one-shot at the next enabled idle edge (one acceptance gap).
- N=0 rejected; N=1 asserts both start/end; max length 2^32-1.
- One-shot stops after N samples and holds final word/index/IQ; next accepted
  start preserves phase. Repeat reloads start word/index without gap or phase
  reset. Latched repeat remains until reset; enable only pauses.
- Only active-high synchronous reset aborts and clears phase/config/state/IQ.
  Flags align with registered I/Q, while exposed phase_increment/chirp_count
  after an edge describe the NEXT scheduled sample (held final state if idle).
- Independent Python model uses closed-form word progression plus independent
  numerical LUT conversion, never RTL constants. Unit tests also independently
  check k*start+step*k*(k-1)/2 phase progression modulo 2^32.

Demo: fs=100 MHz, N=10000, nominal active duration 100 us; samples span
0..99.99 us and endpoint words have 9999 step intervals. Rational nearest/
ties-away rounding: start_word=85899346 (0x051eb852), step=77317 (0x00012e05),
final_word=858992029. Requested 2 MHz -> 20 MHz; actual start
2000000.001862645 Hz (error +0.001862645 Hz), final 19999966.700561345 Hz
(error -33.299438655 Hz). Actual step 1800.176687539 Hz/sample.
No endpoint compensation or hidden last-word adjustment. Final word advances
phase toward the next sample; N isolated I/Q samples provide N-1 differences.

Actual commands/results:
- Before changes .venv/bin/python -m pytest -q: 93 passed in 27.56s.
- .venv/bin/python -m pytest -q verification/pytest/test_chirp.py:
  30 passed in 0.15s, before RTL testing.
- .venv/bin/python -m pytest -q verification/pytest/test_rf_chirp_nco.py:
  3 runners passed in 38.23s: 5 controller + 5 composition + 1 inspection cases.
  Demonstration 10000 consecutive samples: 0 I and 0 Q mismatches; word sequence,
  phase, LUT addresses, start/end/valid all exact. Up/down, zero/min/max signed
  step, lengths 0/1/2/long/max-length prefix, wraparound, stalls, reset idle/active,
  ignored busy starts/config, held start, one-shot/restart and repeats checked.
  Repeat test includes 3x10000 samples without a gap; seeded randomized controls
  cover another 3000 cycles per standalone/composed run.
- .venv/bin/python -m pytest -q fpga/lifcl40/test_chirp_top.py:
  1 passed in 10.33s; startup/acceptance + two 10000-sample repeated chirps exact.
- Final .venv/bin/python -m pytest -q verification/pytest
  fpga/lifcl40/test_nco_top.py fpga/lifcl40/test_chirp_top.py:
  128 passed in 44.53s (116 Python checks, 12 runners / 68 cocotb cases).
  Independently parsed XML: zero failures/skips/errors, all 68 cases pass.
  Includes original 45 Python tests and all prior NCO 10000-sample comparisons.
- verilator --lint-only --Wall for top rf_nco before/after; chirp_controller;
  rf_chirp_nco with all production sources; chirp_top with wrapper sources:
  all final runs pass, no warnings. Existing parameterized NCO tests also --Wall.
- yosys -l reports/logs/m3-generic-yosys.log scripts/synth_chirp.ys:
  PASS; check -assert zero problems; 50.62s user CPU, 76.57 MB peak.
- bash fpga/lifcl40/run_chirp_impl.sh: successful target Yosys and all five
  nextpnr runs. Script uses same LIFCL-40-9BG400C, nco.pdc clock/LED constraints,
  seed 1, per-frequency --write/--fasm/--report/--log, no timing-allow-fail/force.
- .venv/bin/python -m fpga.lifcl40.analyze_chirp_impl: PASS; one EBR, all 1024
  mapped init words match independent sine table, both I/Q connections checked.
- .venv/bin/python scripts/analyze_chirp.py: PASS; both diagnostic PNGs generated
  from RTL I/Q and visually inspected. IQ-derived unwrapped-phase frequency
  ripple relative to exact words: RMS 39746.03 Hz, maximum absolute 97429.90 Hz.
  This is LUT/amplitude phase-quantization ripple, not a numerical mismatch or
  endpoint tuning error. Spectrogram: Hann256/hop32, 0..25 MHz, -60..0 dB.
- fst2vcd waveforms/rf_chirp_nco.fst -o build/rf_chirp_nco.vcd:
  PASS; 19 unique preset signal paths validated. FST 3126 bytes, 107 cycles/
  1.07 us, last transition 1065 ns. Short 16-sample up-repeat/pause/reset/down-one-shot
  inspection configuration, not the full demo. No GUI launched.
  Exact command: gtkwave waveforms/rf_chirp_nco.gtkw.
- sha256sum -c reports/logs/m3-preserved-before.sha256: all five source checks OK.

Generic synthesis comparison: unchanged NCO remains 1775 generic cells/61 state
bits/1113 muxes. Controller adds 830 cells, 164 state bits, 65 muxes; composition
2605 cells, 225 state bits, 1178 muxes. Controller coarse arithmetic: 32-bit
frequency step adder, 32-bit index incrementer, 32-bit length-minus-one subtractor
at acceptance; terminal/zero compare and state muxes. Its five 32-bit registers
plus repeat/busy/two markers account for 164 bits. Not FPGA utilization counts.

Target wrapper: same native U1 12 MHz L13 clock and E17 LED, no PLL; four startup
reset cycles. Demo words constant, enable/start/repeat constant. Activity folds
I/Q/valid/start/end/busy; scheduling monitor outputs intentionally unused.
At actual native fs = 12 MHz words imply 240000.000224 -> 2399996.004067 Hz, active
duration 833.333333 us. Sweep clocks are timing hypotheses, not generated clocks.

Target synthesis PASS (52.79s user CPU, 77.60 MB peak). One DP16K uses both X18
clocked read ports, no duplicated ROM, writes disabled, extra OUTREG bypassed;
existing I/Q output state absorbed into EBR as before. Placed EBR at X83/Y10.
Yosys cells: 51 CCU2, 1 DP16K, 102 FD1P3IX, 4 FD1P3JX, 89 LUT4, 4 WIDEFN9,
3 INV, one each IB/OB/VHI/VLO, three scopeinfo metadata cells (261 total).
Routed utilization: 202/32256 OXIDE_COMB (102 carry-mode/100 other sites),
106/32256 OXIDE_FF, 1/84 EBR, 0 DSP, 1/62 DCC, 0 PLL/LRAM, 2 SEIO33_CORE,
1 VCC_DRV. Relative to M2.5: +152 combinational sites, +68 fabric FF, no extra
EBR/DSP/clock resources. This includes changed NCO increment arithmetic and
harness flags. Constant config specializes the design; full runtime-programmable
FPGA area/timing is not measured, unlike the full programmable generic netlist.

P&R succeeds all runs, zero final overuse/archfail, seed 1 final checksum
0x5c37031c at every frequency. All exit 0. Post-route Fmax = 215.331604 MHz:
12 MHz slack +78.689333 ns; 50 MHz +15.356 ns; 100 MHz +5.356 ns;
150 MHz +2.022667 ns; 200 MHz +0.356 ns. All timing PASS.
Slack derived as 1000/Ftarget-1000/Fmax. Critical path 4.644 ns is EBR DOA9 to
activity XOR/register, about 3.80 ns logic + 0.84 ns routing. Pre-route 208.25 MHz is
not used. Compared to M2.5 estimate 195.350662 MHz, this is +19.980942 MHz and
+0.475 ns margin from a different placed harness; not a controller speedup claim.
No sweep beyond 200 MHz. 215.33 MHz is a database estimate, not hardware maximum;
no external output delay requirement or sample-stream interface is measured.

Warnings/limitations: initial wrapper lint flagged empty monitor connections;
connected them to documented unused_* nets (no warning-disable directives).
Target ABC prints the same combinational-network warning as M2.5; retained.
Generic Yosys and nextpnr no warnings/errors; no functional test failed.
Initial Matplotlib default cache was unwritable; final script uses build cache.
No dependency/tool install. Versions unchanged: Yosys 0.52, nextpnr 0.11.1-31,
prjoxide 0.1, Verilator 5.032, Python 3.14.4; plotting NumPy 2.5.3, SciPy 1.18.1,
Matplotlib 3.11.2. Max-length full 2^32-1 run not simulated; prefix tested.
No mapped gate-level simulation, hardware validation, SFDR spec, external RF,
CPU/bus, dwell, phase offset, multi-lane design or 400 MHz bandwidth claim.

Recommended next milestone only when separately authorized: review contract/
waveforms then physical-board validation with actual silicon/clock checks.
Future programmable FPGA interface and parallel-lane designs require fresh
mapping/timing. Stop after Milestone 3; no RISC-V, FPGA programming or parallel work begun.

Milestone 2.5 implementation results — 2026-09-23

Read AGENTS.md and this memory completely before changes; inspected repository
state (project files remain untracked). The user installed missing tools before
this resumed session. No tools installed by Codex. Milestone 2.5 is COMPLETE
through target synthesis, placement, routing and analysis; no physical validation.
This entry supersedes the preflight blocker below, which is retained as history.

Actual versions: prjoxide 0.1; nextpnr-0.11.1-31-g3edea68e; Yosys 0.52 git
fee39a3284c90249e1d9684cf6944ffbbcbb8f90; Verilator 5.032 (Debian 5.032-1);
system and venv Python 3.14.4. Installed source hashes: Project Oxide
ea3fe12094dec200afcecdf9ed3306f82e6e3eb2, database
8d8174509356fa5bde12db614c230f7c425f9d2b, nextpnr
3edea68ef37eddbe9fc4556de7d51ba08af201a0.

Confirmed target: LIFCL-40-9BG400C, 400-ball caBGA, commercial speed grade 9.
Source: Lattice FPGA-EB-02028-1.7 section 1.3, retrieved from
https://www.latticesemi.com/view_document?document_id=52807; installed nextpnr
--list-devices explicitly lists it. Oxide blinky_evn uses -9BG400CES and
lram_evn uses -8BG400C; these are distinct variants, not interchangeable timing
assumptions. Physical board chip marking/revision has not been inspected.
Native clock: U1 12 MHz at L13, JP2 installed / JP1 removed, from guide Table 5.1.
Oxide lram_evn constraints corroborate L13/LVCMOS33; LED0 E17/LVCMOS33 also
comes from EVN example constraints. No PLL or internal oscillator used.
50/100/150/200 MHz runs are hypothetical timing targets on the same clock input,
not claims of physical clock generation. No external sample-stream timing claim.

Created files:
- fpga/lifcl40/nco_top.sv: unchanged rf_nco instance, four startup reset edges,
  enable=1, odd fixed increment 0x15555555 (~1 MHz at 12 MHz). A registered
  XOR of all I/Q/valid bits retains the complete datapath with one LED output.
- fpga/lifcl40/nco.pdc: clock and activity pins only.
- fpga/lifcl40/run_impl.sh: synthesis plus seeded five-frequency P&R sweep;
  saves per-run exit status, no --force/--timing-allow-fail/programming.
- scripts/synth_lifcl40_nco.ys: actual synth_nexus -family lifcl flow,
  pre-mapping memory snapshot, mapped JSON and statistics.
- fpga/lifcl40/nco_top_cocotb.py and test_nco_top.py: startup plus 10,000 exact
  I/Q/valid/signature comparisons against independent LutNCO model.
- fpga/lifcl40/analyze_impl.py: structural/content audit and timing extraction.
- reports/lifcl40/: coarse and target netlists, routed JSON/FASM at all five
  frequencies, timing/utilization JSON, statuses, statistics, analysis.json.
- reports/logs/lifcl40-*: tool provenance, regressions, lint, synthesis, P&R,
  initial failed experiment, source hashes and artifact audit.
Updated reports/milestone2_5_lifcl40.md, reports/README.md, README.md and memory.
Production rf_nco.sv and sine_lut_12b.svh SHA-256 verified unchanged.

Commands actually run and results:
- command -v and all tool version checks; nextpnr-nexus --list-devices;
  inspected installed Oxide examples, Yosys memory mapping, nextpnr reports.
- .venv/bin/python -m pytest -q: before 93 passed in 31.81s; after wrapper
  addition 93 passed in 28.43s. Exact long-tone regressions still pass.
- .venv/bin/python -m pytest -q fpga/lifcl40/test_nco_top.py:
  one runner/cocotb case passed in 9.16s, zero mismatches.
- .venv/bin/python -m pytest -q verification/pytest fpga/lifcl40/test_nco_top.py:
  final 94 passed in 31.46s; 86 Python checks, eight RTL runners, 56 cocotb cases.
- verilator --lint-only --Wall --top-module rf_nco -Irtl/nco rtl/nco/rf_nco.sv:
  before/after passes. All six prior parameter configurations also pass.
  Wrapper lint with --top-module nco_top and both RTL sources passes, no warnings.
- bash -n fpga/lifcl40/run_impl.sh: passes.
- bash fpga/lifcl40/run_impl.sh: invokes yosys -l
  reports/logs/lifcl40-yosys.log scripts/synth_lifcl40_nco.ys, then
  nextpnr-nexus --device LIFCL-40-9BG400C --json reports/lifcl40/nco-synth.json
  --pdc fpga/lifcl40/nco.pdc --freq F --seed 1 --write ... --fasm ...
  --report ... --detailed-timing-report --log ... for F=12,50,100,150,200.
  Exact commands and filenames are in the saved script/report.
- .venv/bin/python -m fpga.lifcl40.analyze_impl: PASS, physical EBR initialization
  matches all 1024 Python sine-table entries exactly; both I/Q port connections,
  shared clock and disabled writes confirmed.
- sha256sum -c reports/logs/lifcl40-source-before.sha256: both production files OK.

Target synthesis: successful, check -assert zero problems; 47.86s user CPU,
77.14 MB reported peak. One 1024x14 two-read ROM becomes one DP16K with two X18
clocked read ports (native 1024x18 organization). Both existing I/Q register
banks merge into EBR read state; optional extra OUTREG stages are BYPASSED.
No duplication, LUT-ROM mux tree, DSP, distributed RAM or LRAM.
Final synthesis cells: 17 CCU2, 1 DP16K, 34 FD1P3IX, 4 FD1P3JX, 5 LUT4,
4 WIDEFN9, 2 INV, one each IB/OB/VHI/VLO, plus scopeinfo metadata (72 total).

Routed utilization (identical all runs): 50/32256 OXIDE_COMB (34 carry-mode
sites and 16 other combinational sites), 38/32256 OXIDE_FF, 1/84 OXIDE_EBR at
X83/Y10, zero DSP, 1/62 DCC global clock resource, 0 PLL, 2 SEIO33_CORE IOs,
1 VCC_DRV. FFs = 32 phase + 1 valid + 4 startup + 1 activity; 28 I/Q state bits
are in the EBR. Generic 1775 cells/1113 muxes are not target LUT estimates.

Placement and routing PASS all five frequencies, final routing overuse and
archfail both zero. Same seeded route checksum 0x9cb4f9e1 for every run.
Post-route Fmax = 195.350662 MHz in every timing JSON (pre-route 180.18 MHz is
not used). Derived worst setup slack = 1000/Ftarget - 1000/Fmax ns:
12 MHz +78.214 PASS; 50 MHz +14.881 PASS; 100 MHz +4.881 PASS;
150 MHz +1.548 PASS; 200 MHz -0.119 FAIL (nextpnr exit 1).
Other runs exit 0. 200 MHz still routed and saved artifacts successfully.
Critical path is EBR Q DOA8 through wrapper XOR signature to activity FF,
5.119 ns total. Fmax is for this harness, not an isolated-core/hardware guarantee.
150 MHz is the highest passing tested sweep point with positive margin.

Warnings/failed experiments: first segmented synthesis script failed JSON
export because processes remained; failure log preserved. Corrected to explicit
process lowering for snapshot plus full synth_nexus flow, no RTL change.
Successful ABC subprocess emits "Warning: The network is combinational (run
fraig or fraig_sweep)"; retained in log. No nextpnr warnings; one explicit
timing error at 200 MHz. No failures hidden or relaxed. No target gate-level
functional simulation was run; numerical RTL regression and EBR content audit
are distinct from that. All timing is open-source database estimation.

Scaling decision: dual-read ROM is inexpensive on this target; keep portable
architecture unchanged. Straight replication suggests 4/8 EBRs for 4/8 I/Q
lanes (4.76%/9.52% of 84), but no multi-lane implementation or timing measured.
Both ports per lane are occupied. Shared controls, consecutive-sample ordering,
dynamic increments, routing and interfaces need fresh verification; constant
enable/increment harness permits specialization. No 400 MHz bandwidth claim.
Next recommended milestone, only when separately requested: independent chirp
specification/model then controller regression, followed by target mapping with
programmable control before parallel architecture. Physical validation is separate.
Stop after this analysis: no chirp, FPGA programming, JTAG or bitstream pack run.

Milestone 2.5 preflight — 2026-09-23

Read AGENTS.md and this memory completely; inspected repository state before
changes. User now prioritizes CrossLink-NX target mapping before chirp work.
Milestone 2 remains complete; Milestone 2.5 is blocked, not complete.
All existing project files were untracked; no existing source was changed.

Commands actually run: command -v for yosys/nextpnr-nexus/prjoxide/python/python3/
verilator; yosys -V; verilator --version; python3 --version;
.venv/bin/python --version; git status --short; repository file/text inspection;
directory inspection of /opt, /usr/local/bin, /usr/local/share, ~/.local/bin,
~/.cargo/bin and PATH inspection.
Results: Yosys 0.52 (fee39a3284c90249e1d9684cf6944ffbbcbb8f90),
Verilator 5.032 (Debian 5.032-1), system and venv Python 3.14.4.
nextpnr-nexus and prjoxide are unavailable on PATH; prjoxide is also absent from
the default Cargo install directory. No tools installed. Stopped implementation
work as explicitly requested when either Nexus/Oxide is missing.

Created reports/milestone2_5_lifcl40.md with tool results, acceptance status,
upstream-sourced installation commands (not executed), and limitations.
Modified only that report and PROJECT_MEMORY.md. No RTL/wrapper/constraints
created or modified. Tests and lint not rerun for these documentation-only
changes; prior 93-test regression and warning-free lint remain historical results.
Target synthesis, placement, routing, timing sweep: not run.
Exact device/package and board clock/pin: not confirmed at this preflight stop.
Target utilization, ROM mapping/duplication, EBR/DSP use, Fmax/slack: unknown.
No implementation warnings/results are available. No hardware programmed.

The generic synthesis numbers do not answer whether the dual-read ROM is
expensive on Nexus, and cannot support four/eight-lane or 400 MHz scaling claims.
Next step: install/make available Project Oxide and nextpnr-nexus following the
report, then resume Milestone 2.5 with exact target/clock confirmation and baseline
regression. Keep rf_nco unchanged; do not begin chirp or physical-board validation.
This next-step ordering supersedes earlier recommendations to begin chirp next.

Project objective

Develop portable SystemVerilog RF DSP soft IP.

Initial product:

NCO
I/Q waveform generator
FMCW chirp generator

Long-term target:

scalable parallel architecture
approximately 400 MHz complex-baseband chirp bandwidth
eventual use in systems with RF carriers around 8 GHz

The RF carrier and external analog/RF hardware are outside this repository.

Reference FPGA

Lattice LIFCL-40-EVN / CrossLink-NX.

The FPGA is currently a validation target only.

Reusable RTL must remain vendor-independent.

Development environment

Operating system:
Ubuntu installed natively on owner workstation.

Repository:

~/projects/open-rf-ip

Python virtual environment:

~/projects/open-rf-ip/.venv

Installed or confirmed:

Git
Python
Rust
Cargo
Codex CLI

Codex CLI installed version:
0.155.1

Planned OSS toolchain:

Verilator
cocotb
pytest
NumPy
SciPy
Yosys
GTKWave
later: nextpnr-nexus and Project Oxide
Architecture decisions

Use SystemVerilog rather than plain Verilog.

The reusable NCO must not depend on:

RISC-V
Lattice-specific primitives
external DAC
ADC
RF upconverter

RISC-V may later be added as an optional control-plane demonstration.

Python will provide an independent numerical golden model.

RTL verification will use automated sample-by-sample comparison.

NCO initial specification

Initial design target:

phase accumulator: 32 bit
digital I/Q output
initially 14-bit signed samples
fixed-frequency mode first
phase continuity required
chirp generation added after fixed-tone NCO is verified

Future:

phase offset
synchronization
up/down chirp
stepped-frequency chirp
dwell time
multiple output lanes
Relevant architectural reference

TI application note:
AFE79XX as a Chirp Signal Generator, SBAA635.

Useful concepts:

NCO-based chirp generation
32-bit frequency/phase concepts
programmable chirp stepping
dwell control
phase synchronization

Do not copy proprietary implementation details.

Current milestone

Milestone 3 complete through chirp verification and target implementation analysis.
The topmost Milestone 3 entry is the latest result and next-step authority.
Full report: reports/milestone3.md. Milestone 2.5 remains complete; its report is
reports/milestone2_5_lifcl40.md. Earlier preflight blockers/plans are historical.

Milestone 2 complete (historical fixed-frequency baseline):
Portable fixed-frequency SystemVerilog NCO and independent bit-exact Python LUT
model implemented. Latest full regression: 93 pytest tests passed, comprising
86 Python checks and seven RTL runners executing 55 passing cocotb cases.
Exact 10,000-sample comparisons, strict lint, and generic synthesis passed.
The short FST, GTKWave preset, and logical SVG schematic are ready to inspect.
No chirp controller. The original ideal model and its 45 tests are unchanged.
Full readiness report: reports/milestone2.md.

Session history
Initial setup
Native Ubuntu installed.
Repository created.
Python virtual environment created.
Rust installed successfully.
Codex CLI installed successfully.
Codex will be used as the main implementation agent.
Next action

Immediate next step: user inspection of waveforms/rf_nco.gtkw and
reports/rf_nco_schematic.svg. Stop at this inspection milestone.

After inspection, recommended Milestone 3: specify an independent Python chirp
reference first (start/end frequency, increment step, dwell, update ordering,
endpoint and repetition semantics, phase continuity). Then implement a separate
chirp controller and compare its RTL against that reference, preserving the
fixed-tone regressions. This is a future milestone, not part of Milestone 2.
FPGA mapping/timing and parallel architecture remain later work.

Session results — 2026-09-21

Read AGENTS.md and PROJECT_MEMORY.md completely before repository inspection.
Initial repository contained these two untracked files plus an empty directory
skeleton and an existing .venv. Existing directories were retained without
destructive cleanup. No nested AGENTS.md files were found outside .venv/.git.

Verified installed tools by executing version checks and importing packages:
- Python 3.14.4, using the repository .venv.
- NumPy 2.5.3.
- pytest 9.1.1.
- cocotb 2.1.0.
- Verilator 5.032 (Debian 5.032-1).
- Yosys 0.52, git revision fee39a3284c90249e1d9684cf6944ffbbcbb8f90.
All requested tools were available. Nothing was installed.
Tool availability is confirmed; RTL integration/tool interoperability is not yet tested.

Files created:
- .gitignore: excludes virtual environment and Python/pytest caches.
- pytest.ini: test discovery and repository import path.
- requirements-dev.txt: Python development dependency minimum versions, not a lockfile.
- README.md: repository layout and test command.
- docs/nco-reference.md: numerical contract and limitations.
- models/python/nco.py: independent standard-library NCO reference.
- verification/pytest/test_nco.py: 45 parametrized test cases.
PROJECT_MEMORY.md updated; AGENTS.md left unchanged.

Numerical decisions:
- 32-bit unsigned phase and increment, with explicit modulo-2^32 accumulation.
- Return current phase/IQ before incrementing; initial phase defaults to zero.
- Reset retains increment; increment changes preserve phase continuity.
- Frequency word uses exact Fraction arithmetic and nearest rounding with ties
  away from zero; negative frequency is encoded modulo 2^32.
- Require positive sample rate and frequency in the inclusive Nyquist interval.
- I=cos and Q=sin, using binary64 trigonometry; default signed output is 14 bits.
- Symmetric quantization uses +/-8191 at 14 bits, leaving -8192 unused.
  Round the computed scaled amplitude to nearest, ties away from zero.
- No NumPy dependency in the model itself; no chirp or production SystemVerilog.

Actual validation command:
.venv/bin/python -m pytest -q
Result: 45 passed in 0.18s, exit status 0.
Coverage includes frequency conversion and half-LSB ties, frequency error bound,
phase wrapping in both directions, 10,000-sample fixed-frequency sequences,
reset, increment-change continuity, signed I/Q cardinal/diagonal values,
quantization bounds and rounding, and invalid inputs.

Synthesis results: not run; there is no RTL to synthesize.
Verilator lint and cocotb simulation: not run; there is no RTL to verify.
Known limitations: the ideal trigonometric model does not specify hardware
approximation, cycle latency, or reset timing. These must be resolved in the
next fixed-tone milestone before claiming bit-accurate RTL I/Q comparisons.

TI application-note study — 2026-09-21

Read the complete text of TI SBAA635 (July 2024) and visually inspected page 3,
Figure 3-1. Source: https://www.ti.com/lit/an/sbaa635/sbaa635.pdf
The note explicitly uses an NCO with accumulated phase and a sine/cosine LUT.
It supports the architectural direction, but does not define our exact RTL
timing, quantization, or FPGA performance. Its stepped-sweep/dwell concepts may
inform the later chirp specification. Its multiple NCOs must not be equated
with parallel consecutive-sample lanes without further architectural evidence.
Created docs/ti-sbaa635-notes.md with findings and scope boundaries. No TI code,
table data, or diagrams copied into the implementation.

Milestone 2 results — 2026-09-21

Reread AGENTS.md and PROJECT_MEMORY.md completely and inspected repository state.
Confirmed the original 45 tests still passed before writing production RTL.
Tools remain Python 3.14.4, pytest 9.1.1, cocotb 2.1.0, Verilator 5.032,
Yosys 0.52; make and g++ are available. No installations performed.

Created:
- rtl/nco/rf_nco.sv: portable fixed-frequency oscillator.
- rtl/nco/sine_lut_12b_14b.svh: generated signed sine constants.
- scripts/generate_nco_lut.py: independent high-precision LUT generator/checker.
- scripts/synth_nco.ys: generic synthesis with pre/post-mapping reports.
- models/python/nco_lut.py: independent bit-exact amplitude/clock model.
- verification/pytest/test_nco_lut.py: 17 additional Python checks.
- verification/pytest/test_rf_nco.py: three parameterized Verilator runners.
- verification/cocotb/nco_cocotb.py: nine port-level cocotb cases per width.
- docs/nco-rtl.md: numerical, clock, generation and verification contract/results.
Modified README.md, docs/nco-reference.md, .gitignore, and PROJECT_MEMORY.md.
Original models/python/nco.py and verification/pytest/test_nco.py unchanged.
Build outputs and logs go to ignored build/ directories.

Resolved design decisions (supersede the Milestone 0/1 open RTL questions):
- 32-bit unsigned accumulator/increment; explicit modulo arithmetic.
- Signed 14-bit registered I/Q, one pair per enabled rising edge.
- Active-high synchronous reset takes priority over enable; clears phase,
  outputs and sample_valid. First enabled sample is I=8191, Q=0.
- Output current phase before incrementing; an increment update affects the
  next enabled sample. Disabling freezes phase/IQ and clears sample_valid.
- LUT_ADDR_WIDTH supports 2..12; default 10 (1024 entries). Top phase bits
  select Q; I uses the same sine table with a modular quarter-cycle offset.
  Low phase bits remain in the accumulator and are only dropped for lookup.
- Table amplitude is round-nearest/ties-away(8191*sin(2*pi*k/N)). Range
  -8191..8191; -8192 unused. Signed 14-bit hex literals encode two's complement.
- Offline generator uses 70-digit Decimal Taylor evaluation and symmetry.
  Synthesizable RTL contains only constants/integer operations, no real math.
- Smaller tables subsample a 4096-entry master grid during elaboration.
  No runtime LUT file paths or vendor primitives are needed.
- Python LUT model independently computes samples with binary64 sine; it does
  not read the RTL header or import the generator. Full-table RTL comparison
  verifies all 4096 generated entries at width 12.
- Ideal floating-point reference is retained separately for approximation study.

Actual checks and outcomes:
1. .venv/bin/python -m pytest -q
   Before adding Milestone 2 files: baseline 45 passed in 0.16s.
2. .venv/bin/python scripts/generate_nco_lut.py
   Generated header successfully; --check is also exercised by pytest.
3. .venv/bin/python -m pytest -q verification/pytest/test_nco.py verification/pytest/test_nco_lut.py
   62 passed in 0.54s.
4. .venv/bin/python -m pytest -q verification/pytest/test_rf_nco.py
   Three runners passed in 37.99s; 27 cocotb cases passed, zero failures/skips.
5. .venv/bin/python -m pytest -q
   Final full regression: 65 passed in 13.64s (62 Python + three RTL runners).
   At each width 2, 10, 12, both 1 MHz and 10 MHz (fs=100 MHz) matched 10,000
   uninterrupted I/Q samples exactly. FCWs: 0x028f5c29 and 0x1999999a.
   Additional RTL tests passed for reset timing/priority, stalls/resumption,
   zero increment, near-Nyquist 0x7fffffff, wraparound, every LUT entry,
   I/Q quadrature, and phase continuity across arbitrary increment updates.
6. verilator --lint-only --Wall --top-module rf_nco -Irtl/nco rtl/nco/rf_nco.sv
   Passed. Repeated with -GLUT_ADDR_WIDTH=2, 10, 12: all passed, no warnings.
7. yosys -l build/yosys-nco.log scripts/synth_nco.ys
   Passed default-width synthesis, no warnings; all check -assert passes found
   zero problems. Runtime: 49.01s user CPU, 67.74 MB peak reported memory.

Synthesis observations:
- Pre-mapping JSON confirms one sine_lut $mem_v2 ROM, 1024 words by 14 bits,
  10 address bits, two asynchronous read ports, zero write ports.
- Generic synthesis maps ROM into logic: 1775 total generic cells, including
  1113 mux cells, 60 resettable enabled register bits and one valid register bit.
  Register total = 32 phase + 28 I/Q + one valid = 61 bits.
- No vendor primitives, target-specific mapping, place-and-route, or clock
  timing analysis. These cell counts are not Lattice LUT/block-RAM estimates.
- Logs: build/yosys-nco.log, build/nco-memory-stat.txt,
  build/nco-synth-stat.txt, build/verilator-lint-{2,10,12}.log,
  and build/nco_lut_{2,10,12}/simulation.log plus cocotb result XML files.

Known limitations:
- No measured SFDR/spectral specification or target timing/utilization yet.
- Functional RTL regression covers widths 2, 10, 12; Python table checks cover
  every supported width. Generic Yosys synthesis was run for default width 10.
- ROM mapping/duplication for two read ports depends on the target synthesis
  flow. Generic synthesis chose combinational logic; FPGA mapping remains open.
- LUT address width is intentionally capped at 12 for the committed master
  grid; extending it requires regenerating the constants and re-verification.
- No chirp functionality, parallel lanes, or Lattice-specific optimization.

Historical proposal archive — 2026-09-21

Read AGENTS.md and PROJECT_MEMORY.md completely and inspected repository files.
Created docs/reference_initial_nco.md with the user's supplied early NCO/chirp
proposal preserved verbatim and clearly marked incomplete/unverified. The
fragment stops at "chirp_enable = 0: generate a continuous tone." No actual
rf_chirp_nco.sv, generate_lut.py, or tb_rf_chirp_nco.sv source was supplied;
missing code was not invented. The archive records that 100 MHz timing and
Radiant compatibility are not demonstrated results.

Updated AGENTS.md to instruct future Codex sessions not to trust historical
material blindly or treat it as overriding the verified design. Added a README
link. No executable code, RTL, test configuration, or dependency changed.
Validation: read back the archive and guidance; checked the README link target.
Tests/lint/synthesis were not rerun for this documentation-only change. Prior
Milestone 2 results remain the last executed regression/synthesis results.
Next recommended milestone remains the independent Python chirp specification
and reference, followed by a separately verified controller when requested.

Milestone 2 width extension and inspection deliverables — 2026-09-21

Reread AGENTS.md and PROJECT_MEMORY.md completely before changes and again when
the user added the inspection requirements. Inspected the archived earlier
proposal; only prose is available, not an executable NCO/chirp implementation.
Reused the already verified fixed-tone architecture and added the missing
parameterization and inspection artifacts. No chirp-specific logic was inherited
or implemented. No new dependencies or tools were installed.

Architecture updates (supersede the earlier fixed-width limitations):
- Defaults remain PHASE_WIDTH=32, OUTPUT_WIDTH=14, LUT_ADDR_WIDTH=10.
- Supported ranges: 2<=LUT_ADDR_WIDTH<=12,
  LUT_ADDR_WIDTH<=PHASE_WIDTH<=64, 2<=OUTPUT_WIDTH<=16.
- Clock/enable/reset behavior, MSB lookup, quarter-cycle cosine offset, and
  symmetric nearest/ties-away amplitude quantization remain unchanged.
- Master LUT now stores generated signed Q2.46 normalized constants rather
  than already-quantized 14-bit samples. Signed 64-bit elaboration arithmetic
  scales/rounds to the selected output width. No runtime scaling hardware.
- Generator checks every master entry for every supported output width against
  direct 70-digit amplitude quantization, rejecting double-rounding errors.
- Python LUT model independently computes samples from sine, generalizes phase
  width, and explicitly models signed output encoding. The original 32-bit
  ideal model remains the phase source of truth and is unchanged. A new test
  compares 10,000 phase updates between the two Python models directly.
- Differences from archived proposal: fixed-frequency only, verified portable
  Yosys flow rather than assumed Radiant behavior, explicit reset/enable and
  quantization contract; no FPGA 100 MHz timing-closure claim.

Files modified in this follow-up:
- rtl/nco/rf_nco.sv
- scripts/generate_nco_lut.py
- models/python/nco_lut.py
- verification/pytest/test_nco_lut.py
- verification/pytest/test_rf_nco.py
- verification/cocotb/nco_cocotb.py
- docs/nco-rtl.md, README.md, PROJECT_MEMORY.md
Generated header renamed/replaced: rtl/nco/sine_lut_12b_14b.svh ->
rtl/nco/sine_lut_12b.svh. Historical references above describe the earlier file.

Files created:
- verification/cocotb/nco_inspect.py
- verification/pytest/test_nco_waveform.py
- scripts/show_nco.ys (reuses synthesis JSON to avoid repeating synthesis)
- waveforms/rf_nco.fst, waveforms/rf_nco.gtkw, waveforms/README.md
- reports/rf_nco_schematic.svg and reports/rf_nco_schematic.dot
- reports/README.md and reports/milestone2.md (full readiness report)
Existing scripts/synth_nco.ys remains the reusable synthesis entry point.
No modifications to models/python/nco.py or verification/pytest/test_nco.py:
their SHA-256 hashes were checked before/after and are identical.

Actual commands and results:
- .venv/bin/python -m pytest -q verification/pytest/test_nco.py
  Before changes: 45 passed in 0.18s. After changes: 45 passed in 0.16s.
- .venv/bin/python scripts/generate_nco_lut.py
  Generated normalized master table successfully. --check executed in pytest.
- .venv/bin/python -m pytest -q verification/pytest/test_nco.py verification/pytest/test_nco_lut.py
  86 passed in 1.30s.
- .venv/bin/python -m pytest -q verification/pytest/test_rf_nco.py
  Six runners passed in 79.00s; 54 cocotb cases passed with no failures/skips.
  Configurations (phase,output,address): (32,14,2), (32,14,10), (32,14,12),
  (16,8,8), (64,16,8), (12,2,12).
  Both 1 MHz and 10 MHz tests compared 10,000 consecutive I/Q pairs in each
  configuration with zero mismatches. Reset, enable, zero increment, near
  Nyquist, wraparound, all LUT addresses, quadrature and continuity also passed.
  Signed values, unsigned wire encoding, and sample_valid compared each edge.
- .venv/bin/python -m pytest -q verification/pytest/test_nco_waveform.py
  One inspection runner/cocotb case passed in 14.28s, 200 clocks, zero mismatches.
- .venv/bin/python -m pytest -q
  Final integrated result: 93 passed in 30.52s. This includes 86 Python tests
  plus seven runners covering 55 cocotb cases. XML results independently checked.
- verilator --lint-only --Wall --top-module rf_nco -Irtl/nco rtl/nco/rf_nco.sv
  Default passed. Also passed all six listed configurations using
  -GPHASE_WIDTH=P -GOUTPUT_WIDTH=B -GLUT_ADDR_WIDTH=A. No warnings suppressed.
  Logs: build/lint-pP-oB-aA.log.
- yosys -l build/yosys-nco.log scripts/synth_nco.ys
  Default synthesis passed: no warnings; check -assert reported zero problems.
  Yosys reported 56.42s user CPU and 68.94 MB peak memory.
- yosys -l build/yosys-show-nco.log scripts/show_nco.ys
  Schematic generated successfully from the optimized memory-preserving netlist.
- fst2vcd waveforms/rf_nco.fst -o build/nco_inspect/inspection.vcd
  Conversion succeeded; checked all ten unique GTKWave preset paths exist.
  SVG also rendered using dot -Tpng and visually inspected.

Waveform and inspection details:
- waveforms/rf_nco.fst: 1823 bytes after final regression.
- 100 MHz simulated clock, constant 0x1999999a tuning word (~10 MHz tone).
- 200 clocks / 2 us, with reset, disabled interval, enabled tone, five-clock
  pause, resumed tone, reset while enabled, and restarted tone. Last signal
  transition is at 1995 ns; simulation ends at 2000 ns.
- Contains clk, rst, enable, phase_increment, phase, q_address, i_address,
  i_out, q_out, sample_valid. Save file aliases reset/phase_inc/phase_accumulator
  and includes signed I/Q values and analog-step traces.
- Exact command from repository root: gtkwave waveforms/rf_nco.gtkw
  Alternative: gtkwave waveforms/rf_nco.fst
- GTKWave and fst2vcd were present; GUI was not launched. Save paths were
  validated against FST-converted signal declarations.

Synthesis/resources and diagram:
- Before generic mapping: one 1024x14-bit $mem_v2 ROM, two asynchronous read
  ports, no write ports; one 32-bit phase adder, one 10-bit address adder.
- Register bits: 32 phase, 28 I/Q, one valid = 61. Three $sdffe word cells
  (phase/I/Q), one $sdff valid cell. Seven total word-level cells including ROM
  and adders. No runtime multiplier or shifter found in the optimized JSON.
- Generic gate mapping: 1775 cells, including 1113 muxes, 60 enabled register
  bits and one valid register bit. ROM maps into combinational logic; no memory
  cells remain afterward. Counts equal the previous default implementation.
- reports/rf_nco_schematic.svg (62373 bytes) and .dot show the optimized logical
  structure with the ROM retained before gate mapping. Not FPGA place/routing.
- Graphviz 14.1.2 was available; production tool versions unchanged.

Readiness and limitations:
- Ready for Milestone 2 simulation, exact comparison, lint, generic synthesis,
  and user inspection. All applicable checks passed.
- Not a claim of FPGA deployment readiness, timing closure, board validation,
  SFDR qualification, or target block-RAM utilization. Generic Yosys synthesis
  covers defaults; simulation/lint cover six representative configurations,
  not every possible parameter combination. The preset was not GUI-tested.
- No chirp, nextpnr, FPGA programming, wrapper, CPU, converter, or parallel lanes.
- Immediate next step: inspect FST/preset and schematic. Any chirp model and
  controller are a future separately requested milestone, not automatic work.

Schematic location clarification — 2026-09-22

User could not locate the schematic from the report's relative link. Read
AGENTS.md and PROJECT_MEMORY.md completely and checked repository state.
Confirmed reports/rf_nco_schematic.svg exists (62373 bytes), along with its DOT
source. The link in reports/milestone2.md correctly resolves relative to that
report's directory. Added the repository-relative and full workstation paths
and an xdg-open command to make the location explicit.
Changed only reports/milestone2.md and PROJECT_MEMORY.md. No regeneration or
RTL/tests/synthesis rerun was needed; previous validation results remain in
effect. Next step remains user inspection of the schematic and waveform.

## 2026-09-28 — Milestone 4A physical liveness passed; 4A.3a capture architecture

Read AGENTS.md and all prior PROJECT_MEMORY.md before changes. Latest user observation supersedes earlier pending physical statuses: SRAM programming, static A/B LED states, native clock, sequential LEDs and repeating chirp-liveness LED activity **physically passed**. Native 12 MHz clock requires **JP2 shorted**; retain JP1 open. These observations establish liveness, not digital sample accuracy. Production NCO/chirp RTL remains unchanged (SHA256 checked this milestone).

Milestone 4A.3a selected **FT2232H channel B MPSSE I²C** for frozen 1024-sample readback. Official board guide FPGA-EB-02028-1.7 sections 6.1/6.2 and schematic A.3/A.7 show populated BDBUS0 → SCL/F20 and BDBUS1/2 → SDA/E20, with 4.7k pull-ups to 3.3 V. UART F16/F18 requires DNI R15/R17; tty existence does not establish that wiring. Raspberry Pi M7/M4 bridge links are also DNI. No additional hardware needed for the selected path. JTAG user-RAM readback would require new device-specific support and was not selected.

Read-only host evidence: 0403:6010, Lattice CrossLink-NX Eval Board, serial OWNER_SERIAL; `/dev/ttyUSB0` interface A, `/dev/ttyUSB1` interface B, corresponding stable by-id symlinks. Sysfs 1-1.3; USB bus001/device010 at inspection (not a stable device number). Both bound to ftdi_sio. Filtered lsusb returned no match, but sysfs, tty symlinks and lsusb tree confirmed identity. Host user lacks dialout membership, USB node root:root 0664; sudo prepared for initial reader. No udev/group changes made. PyFtdi/PyUSB not installed in venv; manual pip prerequisite documented. No tty opened and no I²C transactions performed.

Created board-specific `fpga/lifcl40/capture/`:

- RTL: `capture_store.sv`, `capture_i2c.sv`, `capture_readback_top.sv`; no reusable/production RTL touched.
- `capture.pdc`, `build.sh`, `audit.py`.
- Simulation: `sim_top.sv`, `test_capture.py`, `capture_cocotb.py`, `integration_cocotb.py`.
- Host infrastructure: `read_capture.py`, `test_format.py`.
- Report: `reports/milestone4a3a_capture_readback_architecture.md`.

Architecture: passive tap of unchanged rf_chirp_nco, physical configuration start word178956971, signed step53692, length10000 at12MHz. First valid chirp_start triggers exactly1024 consecutive valid cycles; gap aborts with sticky error. RAM freezes permanently after done; later core activity does not overwrite it. Four-cycle initialized startup reset; manual SRAM reload rearms. Capture RAM1024x32=32768bits, twoEBRs. Omit optional phase/count metadata. All captured chirp_end flags are zero because this block is the first1024 of10000 samples. LEDD3 ON indicates capture_done; D4 ON indicates error (active-low).

Protocol: 25kHz I²C fabric target seven-bit0x2A; two-byte big-endian pointer followed by repeated START/read. 16-byte RFC1/version/status/count/width header plus4096 payloadbytes, total4112. Each little-endian32-bit record: I[13:0], Q[27:14] signedtwo's-complement, valid28,start29,end30,reserved31. Implicit index0..1023. No clock stretching; open-drain SDA. Host reads64-byte chunks, reads image twice and rejects disagreements, checks framing/flags and writes CSV `index,I,Q,valid,chirp_start,chirp_end` plus rawbinary. Double-read agreement is not a numerical-correctness proof. No actual hardware capture file created.

Pin ownership: sysCONFIG guide FPGA-TN-02099-3.6 §7.3 documents disabling I²C/I³C persistence to use general I/O, also requiring no slave Quad SPI persistence. Built-in configuration readback cannot read user EBR contents. Installed nextpnr does not support ldc_set_sysconfig; build explicitly appends Oxide database FASM disable settings for configuration I²C/I³C/slave SPI and unused hard user-I²C persistence. Pack/unpack confirms settings; final E20 is bidirectional with constant-zero output data and controlled enable. This prepares but does not physically prove user-mode ownership.

Actual results:

- Isolated cocotb capture/I²C test:1PASS (all1024 records, freeze, gap error, NACK/wrongaddress, boundaries, repeatedSTART/STOP).
- Integrated capture + existing physical-wrapper cocotb regressions:3PASS;1024 stored records exactly match independent Python chirp model in simulation.
- Format/parser pytest:7PASS; existing Python NCO/chirp/LUT/waveform tests:117PASS.
- Verilator --Wall clean. Yosys synthesis/check PASS; expected generic tristate warning audited at final pad.
- nextpnr LIFCL-40-9BG400C placement/routing/timing PASS, recognized12MHz.
- Whole prototype349COMB,155FF,3EBR,0DSP; routedFmax198.9257965MHz; derived internal setupslack+78.3063332ns at12MHz.
- Retained-name attribution: productionchirp152COMB/101FF/1EBR; capture/transport/startup/wrapper197COMB/54FF/2EBR. This is post-optimization attribution, not exact marginal cost from isolated synthesis; earlier liveness wrapper differs.
- Actual pins allLVCMOS33: L13clock,F20SCL,E20SDA,E17LED0,F13LED1. PDC explicitly consumed and routed-pin audit passed.
- Oxide packing/unpacking/repacking byte-identical; audit PASS. Initial simulation START-edge bug and initial FASM tile-name syntax error fixed before final successful tests/build. No production regression failure.

Bitstream: `build/lifcl40/capture_readback.bit` (Nexus binary, temporarySRAM). SHA256 `16b03150a1ddfea42d373e377abdd2eec3bbaeb8c0243236d3f4aa12b493f67e`. Logs/netlists/FASM/timing/audit/hash under `build/lifcl40/capture_readback/`; simulator logs under `capture-simulation/` and `capture-integration/`. Final complete build script ran successfully, including lint/synthesis/P&R/pack/roundtrip/audit. Subsequent script-only addition records pre-build production hashes automatically for clean-directory reproducibility.

Prepared manual commands, **NOT executed**:

```bash
cd /home/OWNER/projects/open-rf-ip
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/capture_readback.bit
.venv/bin/python -m pip install pyftdi
sudo .venv/bin/python fpga/lifcl40/capture/read_capture.py --url ftdi://ftdi:2232h:OWNER_SERIAL/2 --output reports/hardware_capture/capture_1024.csv
```

Use programmer and reader sequentially, never concurrently; close other serial/USB applications. PyFtdi uses libusb/interface2, not ttyUSB1. Output paths must be new; sudo outputs are root-owned. No automatic programming performed. Timing report covers internal synchronous paths, not external asynchronous I²C timing. Hardware transport, electrical timing, configuration-pin release and hardware sample accuracy remain untested. No full comparison, spectrum, high-purity or lane work done.

Next recommended substep: user manually loads prototype, checks D3done/D4error status, installs host dependencies if needed, runs reader and provides data or exact error. Establish transport reliability before a separate hardware-vs-Python comparison milestone. Milestone4A.3a architecture/prototype prepared; physical sample comparison has NOT been performed. Stop here.

## 2026-10-03 — Milestone 5 / 5A public commit preparation and final audit

Read AGENTS.md and complete PROJECT_MEMORY.md before repository audit. HEAD and
origin/master were 71691d62aa119ca9bd8ddc7cbf01222e80a7b4a0 (Milestone 4). User
explicitly authorizes a second local commit, prohibits push/tag/release, hardware
access/programming and Milestone 6. No historical commit rewritten; no production
RTL/model/decoder/capture numerical change made during publication cleanup.
Existing M5 parameterized controller change included as previously validated.

Selected 45 changed/new public files (full allowlist and SHA256 inventory under
reports/git_hygiene/milestone5/): production high-purity RTL/wrappers, quarter ROM
and generator, independent model, model/RTL/capture tests, RFC2 decoder/reader,
production harnesses/builds/audits, spectral/physical analyses, public docs/README,
three canonical docs/images PNGs, raw HP CSV/BIN and two compact metadata JSONs.
Generated ROM retained because synthesis includes it directly, matching M4 policy.
All M4 files retained; compact RTL/LUT/models/physical capture bytes preserved.
.gitignore now exposes only four selected reports files; historical experiments,
private notes, environments, logs/builds/toolchains and duplicate report images
stay local. AGENTS.md and this memory remain ignored. .gitattributes preserves
HP CSV CRLF and BIN exactly, following unchanged M4 attributes.

Public-layout fixes: compact fixtures now use examples/physical_capture; simulation
writers create derived directories; spectral study no longer requires ignored M3.5
numerical.json (same 72 bins independently reproduced); integration audit reads
M4 baseline from Git history. Physical manifest retains original raw/production
hashes, records bitstream hash separately (optional local check), and records
historical hashes for updated documentation/two test infrastructure files.
Original pre-publication manifest/results/docs/comparator copied to local
reports/git_hygiene/milestone5/originals. Pure comparator writes derived outputs,
never published raw/metadata. Curated result JSON records actual fresh-layout run.
README/docs cover both modes, active-edge latency, RFC2, exact methodology,
100 MHz production harness timing versus 12 MHz physical wrapper, numerical-only
SFDR and scope limits. No ignored report links in public Markdown.

Commands actually run successfully:
- Established seven-file M5A pytest command: 87 passed in 51.74s in working repo.
- Same command in /tmp/open-rf-ip-m5-public-check containing ONLY 130 intended
  public files, empty build tree and reused .venv dependencies: 87 passed in
  86.15s, exit0. Includes six Verilator --Wall production/capture runners; no USB.
- analysis/verify_high_purity_hardware.py: PASS in working repo and public-only
  export WITHOUT a bitstream/internal evidence dependency. HP1024, all five
  fields0, alignment0, max/RMS I/Q0, rawRFC2/CSV1024 exact. Compact1024 also exact.
- analysis/high_purity_integration.py in fresh public export: PASS; worst/median
  HP92.4072010702/96.2735844937 dBc; compact56.2835947793/60.1974990750.
- analysis/audit_high_purity_integration.py: PASS against retained existing
  synth/P&R artifacts; four logical ROMs exact, physical 1/16 EBR banks checked.
  No synthesis/P&R/bitstream rebuild; prior engineering synthesis results retained.
- Full staged blob SHA256/allowlist, secret/local-path scan, Python AST and shell
  syntax, Markdown public links, diff--check, full ROM deterministic generation,
  evidence/metadata exactness and PNG verification passed. All three PNGs viewed,
  two2520x1350 and one2520x1980, byte-identical to verified M5A originals.
- An initial local audit helper invocation from /tmp lacked repository import
  path; corrected with PYTHONPATH=. No project regression failed.

Evidence unchanged: HP CSV25318bytes/1024records SHA256
 d90676b2796dce1993dc3756796df85f03ddd10a45332cc22f80b871d2d3b52d;
RFC2 BIN5136bytes SHA256
 a330767ded866da6afb130b27300448921d562ead2fba65afed027f73783b964;
local loaded bitstream SHA256
 206f10e0fd0d69f60f4fae54c2ea8535497e5fe8818cf2dbf2cc27222277233e.
Staged scope45 files,19930insertions/52deletions, mostly16384 ROM assignments.
No build/.venv/cache/waveforms/logs/credentials/private guidance staged. Local
reports and artifacts preserved. Next action: execute authorized exact-title
commit, verify hash/parent/tree/status, then stop without push.

Post-commit validation: created ec54808aebc840e8640408288d5fdd50d3099100
Milestone 5: physically validate high-purity FMCW waveform engine
45 files,19930 insertions,52 deletions. HEAD parent is exact unchanged M4
71691d62aa119ca9bd8ddc7cbf01222e80a7b4a0; repository now has2 commits.
All130 committed blobs match audited public SHA256 inventory. git status --short
is empty; master is one commit ahead of origin/master. Private/ignored files
remain on disk. No push, tag, release, hardware access or Milestone6 work.
MILESTONE 5 / 5A GIT COMMIT: COMPLETE. Next: user-approved push only.

## 2026-10-04 — Milestone 6.0 / 6.1 CPU-independent control plane complete

User explicitly superseded the prior publication-only task: begin M6.0/6.1,
without VexRiscv/firmware/hardware access/commit/push. Read AGENTS.md and this entire
memory first. Actual starting clean HEAD was published
22d35c719705a90a935944ee9b5be3e4987aa841, preceded by 6ad4805 and unchanged
71691d62aa119ca9bd8ddc7cbf01222e80a7b4a0. The earlier ec54808 local-publication
entry is historical, not the current public baseline. No history rewritten.

M6.0 decision: WE STAY WITH RV32. CPU is a control processor, never a sample/DSP
processor. Genuine64-bit waveform words use paired32-bit LOW/HIGH shadow words
and one-edge atomic COMMIT, avoiding an RV64 requirement. Initial bus is32-bit
Wishbone B4 Classic,16-bit BYTE addresses, same waveform clock, synchronous reset.
Separate protocol adapter and CSR core preserve a future AXI/APB/USB adapter
boundary. Purity remains compile-time; separate compiled tone/chirp wrappers use
one existing production datapath each. No vendor primitives in reusable control.

ABI1.0 =0x00010000, IP_ID0x4f524649. Register map:
0x00 ID,04 ABI,08 CAPABILITIES,0c SCRATCH,10 COMMAND,14 STATUS,18 ERROR_STATUS,
1c CONFIG_SEQUENCE,20 shadow MODE,24 immediate RUN_CONTROL,
28/2c NCO_PHASE_INC_LO/HI,30/34 CHIRP_START_LO/HI,38/3c CHIRP_STEP_LO/HI,
40 CHIRP_LENGTH,44 CHIRP_CONFIG(repeat bit0).48..7f reserved,all unmapped ERR.
Capabilities compact tone0x25/HPtone0x26/compact chirp0x39/HPchirp0x3a.
MODE0tone/1chirp must match compiled engine. Undefined advertised bits zero.

Bus edgeA captures, B executes/registers ACK or ERR/read data, C consumes response,
D earliest next capture with CYC optionally high. ACK/ERR never simultaneous.
Byte selects honored for ordinary/shadow writes; command SEL must15 and exactly
one defined bit. Illegal address/RO writes return ERR+ILLEGAL_BUS_ACCESS;
semantic command rejections ACK but latch errors, no partial execution. Pre-B
abort no side effect, post-B abort cannot undo write. Reads return pre-B values.

Reset deterministic, valid/dirty/sequence/run0. Shadow writes never alter active;
even SEL0 marks dirty. Successful COMMIT validates entire bank, atomically copies
three64-bit pairs/length/repeat, valid1 dirty0 sequence+1 modulo2^32. Failed/busy
commit preserves all active bits/valid/sequence/shadow. Compact unsignedHIGH0;
signedstepHIGH exact sign extension; all fields validate even unused pairs.
High-purity retains full64 bits. UnsupportedMODE/reservedCHIRP_CONFIG reject.
Chirp length0 COMMIT rejects (preserves original engine no-start behavior; direct
zero-length numerical engine contract unchanged). No STOP_FREQ/frequency clamps.

COMMAND bits0COMMIT/1START/2CLEAR_STATUS. STATUS bits0BUSY/1DONE/2ERROR/3DIRTY/
4VALID/5RUN_ENABLE. Errors bits0COMMIT_WHILE_BUSY/1START_WHILE_BUSY/2DIRTY_START/
3INVALID_START/4INVALID_CONFIGURATION/5BAD_COMMAND/6ILLEGAL_BUS_ACCESS/
7START_WHILE_DISABLED. CLEAR_STATUS sole clear; same-edge real completion wins.
START requires valid/clean/notbusy/enabled, never implicitly commits. Tone has
no START/DONE state machine, uses immediate RUN_ENABLE. Tone COMMIT while running
rejects; paused tone commit preserves phase and pending HP output as before.

START pulse registeredB, acceptedC=E0: compact firstsampleE1, HP firstsampleE2.
No extra sample pipeline. RUN_ENABLE B affects engineC; pause freezes exact phase
and pending HP sample/markers, bus still usable, dirty shadow does not pause an
active waveform. Wrapper BUSY covers pendingSTART through real final output,
including HP scheduler-idle/pending-output pause. Repeat stays busy until reset;
no stop/abort except reset. All these choices documented, including limitations.

New public candidates (21 files, all intentionally untracked; no staging):
rtl/control/{openrf_control_pkg,openrf_wb_slave,openrf_csr_core,openrf_control,
openrf_controlled_nco,openrf_controlled_chirp}.sv;
spec/control_registers.json; scripts/{generate_control_registers,control_plane_sources}.py;
models/python/{control_registers,control_plane}.py;
verification/pytest/{test_control_register_map,test_control_plane_model,test_control_plane_rtl}.py;
verification/cocotb/{control_bus,control_plane,control_waveform}.py;
fpga/lifcl40/control_plane/{build.py,control_plane_top.sv,control.pdc};
docs/control_plane.md. Internal reports/milestone6_control_plane.md and supporting
reports/control_plane tree stay ignored, as does this memory. Generator --check
prevents SV/Python address/bit divergence; independent state model uses the ABI
constants but does not parse RTL or modify numerical references.

Actually executed results:
- New model/map/RTL pytest suite:28 passed, final17.64s (20 Python,8 cocotb runners).
- Four bus configurations: exact byte access/ACK/ERR/reset/status/commands,
  dirty/valid/sequence wrap, all3 atomic pairs both write orders, busy and invalid
  rejection, captured-request abort/reset,250 random transactions per build.
- Four CSR-configured waveform tests:10000 samples EACH compact tone,HPtone,
  compact chirp,HPchirp. All I/Q/valid/start/end mismatch counts0; every clock also
  compares full phase. No alignment/tolerance/normalization. Pause/resume,shadow
  traffic,signed extremes,modular wrap,length1/2,repeat,HP final-tail pause tested.
- Existing public offline regression219 passed in191.06s; compact/HP numerical
  models,NCO/chirp,production modes,FPGA-top simulations,RFC1/RFC2,capture
  simulation,compact/HP saved physical comparison. Total247 distinct pytest cases.
- Separate verify_high_purity_hardware.py:BIT-EXACT PASS,1024 saved records,
  I/Q/valid/start/end0,offset0,max/RMS I/Q0,raw RFC2/CSV exact. No device access.
- Strict Verilator --Wall lint:10 implementation invocations plus all RTL runners
  pass, no warnings/suppression pragmas. Initial compact upper-bit unused warning
  fixed at explicit validated control boundary. Final Yosys signed-cast resizing
  notice fixed only by sized engine_step wire in new wrapper; affected builds and
  all28 new tests rerun. Frozen datapath unchanged.
- Generic Yosys (word comb cells/register bits/logicalROM/multipliers):
  control compact147/704/0/0,HP141/704/0/0;
  controlled compact tone143/543/1024x14/0,HPtone154/648/16384x17/0;
  compact chirp189/774/1024x14/0,HPchirp207/1009/16384x17/0.
  Memory-preserving synth through fine stage +check-assert. Zero control RAM/DSP.
  Shadow-array-to-register warning intentional; ABC combinational notice retained.
- Final LIFCL-40-9BG400C seed1 routed100MHz (COMB/FF/EBR/DSP/Fmax/slack100ns):
  compact tone892/576/1/0/159.489639MHz/+3.730;
  HPtone1254/687/16/0/125.707100MHz/+2.045;
  compact chirp1176/807/1/0/143.533798MHz/+3.033;
  HPchirp1635/1048/16/0/127.356087MHz/+2.148.
  All100MHz passes, all offline Oxide packs pass.12MHz margins derived positive
  from same routes, no separate12MHz routing or physical timing validation.
  HP critical paths remain ROM-to-I/Q; compact chirp worst path is captured CSR
  address to shadow-register enable, still comfortably meets100MHz.
- Deltas to M5 constant-control reference harness (COMB/FF/EBR/DSP/FmaxMHz):
  compact tone+842/+538/0/0/-35.861;HPtone+772/+570/0/0/+1.499;
  compact chirp+958/+701/0/0/-55.709;HPchirp+1003/+829/0/0/+0.307.
  These include dynamic operand retention and different harness, NOT isolated
  marginal CSR costs. No CPU resource claim. ROM EBR allocation unchanged.

Feasibility harness is synthetic55-bit input shift chain plus reset/output
registers,4 explicit package pins, no serial protocol/host bridge/board demo.
Initial unconstrained-IO routing attempt stopped before placement; corrected
with explicit valid sites and compact synthetic stimulus. Logs preserved.
No generated image programmed. Tools:Verilator5.032,Yosys0.52 fee39a3284,
nextpnr0.11.1-31-g3edea68e,prjoxide0.1.

Frozen SHA256 audit:all130 pre-existing tracked files identical, including models,
RTL,ROMs/tests/docs/raw captures. HP CSV d90676b2796dce1993dc3756796df85f03ddd10a45332cc22f80b871d2d3b52d;
HP BIN a330767ded866da6afb130b27300448921d562ead2fba65afed027f73783b964.
Compact capture hashes also checked. Existing evidence never rewritten.
HEAD unchanged,index empty;21 new public candidates untracked, private reports,
memory,builds/generated bitstreams/logs ignored. No commit or push performed.

MILESTONE 6.0 / 6.1 CONTROL PLANE: PASS.
Known boundaries:single clock,Classic nonpipelined bus,compile-time engine/profile,
no active-readback ABI,no live busy commit,no stop except reset,no physical control
interface validation. Wishbone is control/status only; future AWG DMA/FIFO/memory
path is not implemented. No CPU/VexRiscv/firmware/Linux/GUI/amplitude/burst/DAC work.
Next recommended step: architecture review, then user-approved Milestone6.2 —
VexRiscv simulation integration at the existing Wishbone boundary. Stop here.


## 2026-10-05 — Milestone 6.0 / 6.1 freeze and local commit audit

Read AGENTS.md and all1786 previous PROJECT_MEMORY.md lines completely. User
explicitly authorizes local git commit only, no push/tag/release/hardware/CPU or
Milestone6.1A work. Starting HEAD22d35c719705a90a935944ee9b5be3e4987aa841 matches
origin/master; no tracked or staged modifications, exactly21 M6 public candidates.

Freeze preserved exactly: all21 files match SHA256 from completed M6 acceptance;
all130 old tracked files match baseline Git blobs and prior SHA256. No production,
model,ABI,test,documentation or .gitignore cleanup edits needed. Generated SV/Python
register map --check PASS. All21 additions staged explicitly; complete1772-line
patch inspected,1646 insertions/0deletions. Staged blob hashes equal tested files.
Security/machine-path/Python syntax/document links checks PASS. No private guidance,
report tree,bitstream,log,cache,temporary material or unrelated change staged.
.gitignore already covers all generated/private artifacts; local files retained.
Initial index write denied by read-only sandbox; authorized escalated git add
succeeded. No policy rejection or public source change.

Final combined established offline regression:247 passed in223.42s (28 new +219
prior). Command is the three test_control*.py files plus the complete prior public
suite recorded above; log reports/git_hygiene/milestone6/regression.log. Exact
compact/HP tone/chirp each10000 samples,all I/Q/valid/start/end mismatches0,
no alignment correction; pause/phase continuity,three64-bit pairs both write
orders,failed commit isolation,status and command errors PASS. Pending HP final
sample protected while paused. Verilator --lint-only --Wall rerun across all10
saved production/harness configurations:PASS,no warnings or suppressions.

Standalone offline verify_high_purity_hardware.py PASS:1024 saved samples,
allfivefields0,offset0,max/RMS I/Q0,rawRFC2/CSV exact. Physical CSV/BIN and published
metadata unchanged. No device access. Existing six generic netlists re-audited
against summary;zero control memories/multipliers. Current source matches final
accepted source inventory,so implementation rebuild unnecessary. Raw timing JSON,
routed cell counts and logs confirm final LIFCL40 resources/Fmax:
compact tone892COMB/576FF/1EBR/0DSP/159.490MHz;
HPtone1254/687/16/0/125.707MHz;
compact chirp1176/807/1/0/143.534MHz;
HPchirp1635/1048/16/0/127.356MHz. All100MHz PASS.

Public scope:6 control SV modules/package,CSR JSONspec,generator/shared source
manifest,independent model/generated Python constants,3pytest+3cocotb files,
3LIFCL feasibility files,docs/control_plane.md. Private report/memory and complete
reports/control_plane retained locally. Freeze audit artifacts under ignored
reports/git_hygiene/milestone6 include allowlist/hashes,full staged patch,regression,
lint,implementation/exact-comparison audits and exact requested commit message.

All pre-commit gates PASS. Executing authorized commit next with exact title:
Milestone 6: add verified CPU-independent control plane
The Git log and final response are the authoritative resulting commit hash/status.
This memory is recorded before commit so no project files need modification after
post-commit validation. No source edits or further tests planned. Next action after
successful local commit: stop for user's manual push; do not start6.1A/6.2.


## Milestone 6.1A — verification hardening (completed work, blocked signoff)

Final result: **MILESTONE 6.1A VERIFICATION HARDENING: FAIL**.
Reason: **Independent second-simulator gate not executed / SECOND SIMULATOR
NOT AVAILABLE.** All executed verification gates pass; no production RTL bug
was discovered. Do not advance to Milestone 6.2 on this result.

Starting HEAD was confirmed clean at
`9b853ad1b9596229859ed35ae2ce5324b7ba891f`; no commit or push was made.
The purpose was to reduce reliance on Verilator alone before CPU integration,
without changing any waveform/control functionality. All 151 baseline tracked
files retain their starting SHA256, including 14 production RTL files, numerical
models, ROM source, compact/HP captures and physical-verification metadata.

Added public candidates (all still uncommitted):
- docs/verification_policy.md
- scripts/run_verification_signoff.py
- verification/formal/openrf_wb_formal.sv
- verification/formal/openrf_csr_formal.sv
- verification/signoff/reset_stress.py
- verification/signoff/transactions.py
- verification/signoff/cross_sim.py
- verification/signoff/formal.py

The ordinary deterministic regression is unchanged. Signoff uses locally
documented Verilator `--x-initial unique --x-assign unique`, with runtime
`+verilator+rand+reset+2 +verilator+seed+N`. Seeds 61101–61110 passed for all four
standalone CSR configurations (40 runs); seeds 61101–61103 passed for each
controlled compact/HP chirp (6 runs). Every run includes new reset stress and
the original test: 46 runs / 92 cocotb testcase executions. All 644 targeted
reset scenarios passed. Initial public probes vary across CSR seeds; post-reset
behavior agrees exactly. No fast-X signoff option or unsupported blackboxing.

Common version-1 directed/random JSON transactions and public-port transcripts
are ready for Verilator/Icarus. Both profiles passed the Verilator/Python side:
94 directed transactions, plus 500 additional transactions per seed 61201–61205.
There are 12 replay testcase executions. The second-simulator branch remains
UNEXECUTED; do not infer agreement from a Verilator-only run. PATH and additional
installed/local tool trees contained no Icarus/vvp, VCS, Xcelium, ModelSim/Questa,
CVC or NVC. No tool was installed or downloaded. Local Ubuntu package metadata
lists iverilog 12.0-3; minimum user action is `sudo apt install iverilog`, followed
by rerunning the complete signoff. That command was not executed.

Formal uses Yosys 0.52 built-in SAT/ezMiniSAT (no SBY/external SMT solver installed).
133 assertion instances passed unbounded temporal induction: 9 Wishbone at k=3;
31 CSR checks in each compact/HP × tone/chirp configuration at k=2. Invocation
uses -seq 4 -tempinduct -maxsteps 12, including base cases. Only environment
assumption: first-edge reset; later inputs/reset/busy/done are arbitrary. Covers:
49/49 individual witnesses within 24 steps. Wishbone also passes 24-cycle BMC.
A deep monolithic CSR BMC timed out at 120 seconds and is preserved, not claimed
as a pass; successful induction supplies the invariant proof. Scope includes
protocol timing, decoding, active tuple atomicity for all three pairs, byte writes,
compact representation, dirty/valid/sequence, START/errors/sticky/reset/run control.
It excludes numerical waveform/ROM proof. Observer fanout is proof-netlist-only
with connect -nomap -nounset; production files have zero changes.

Harness-development issues were preserved and classified in
reports/verification_hardening/development/: Yosys assertion-label syntax,
clocked $check lowering, unreachable ghost-monitor state during initial induction,
undriven observer alias wiring, and deep CSR BMC timeout. No simulated mismatch
or randomized seed failure occurred. Final proofs retain all intended assertions.

Complete offline runner executed successfully through all stages and correctly
returned exit 1 / FAIL for the missing simulator gate. Final existing regression:
247 passed in 219.73 seconds (earlier independent run 247 passed in 227.17 seconds).
No new pytest collection cases; two new cocotb functions executed 58 times
(46 reset + 12 replay), plus 46 randomized repetitions of existing tests.
All four compact/HP tone/chirp configurations still match their independent
models for exactly 10,000 main samples each, zero I/Q/valid/start/end mismatches,
no tolerance or alignment search. Saved physical comparisons remain passing.
Strict --Wall lint passes for six core/wrapper/profile builds; generator --check
passes. No production RTL warning suppressions were added.

Tool versions: Verilator 5.032 (Debian 5.032-1); Yosys 0.52
fee39a3284c90249e1d9684cf6944ffbbcbb8f90; Python 3.14.4; pytest 9.1.1;
cocotb 2.1.0; ccache 4.12.3. Runner enables installed ccache via process-local
OBJCACHE and repository-local build cache. No global configuration changes.
Verilator supports output splitting/hierarchical mechanisms; none were enabled
or benchmarked. No speedup claim. No repeat synthesis/place-route was needed for
unchanged production source; prior Milestone 6 figures remain the relevant evidence.

Internal report: reports/milestone6_1a_verification_hardening.md.
Detailed tool/random/cross/formal/signoff results, logs, vectors, transcripts,
proof scripts, witnesses and source/evidence hashes:
reports/verification_hardening/. These and PROJECT_MEMORY.md remain local/ignored.

Next action: complete the independent-simulator gate of Milestone 6.1A after
user-managed installation, then review whether to begin **Milestone 6.2 —
VexRiscv simulation integration**. No VexRiscv, firmware, hardware access,
waveform features, commit or push occurred. All prior frozen numerical contracts
remain unchanged.

## Milestone 6.1A closure — independent simulation PASS and local commit

This entry supersedes the earlier missing-simulator FAIL status, retained above
as history. Read AGENTS.md and all 1932 existing memory lines before closure.
Starting HEAD and origin/master both matched
9b853ad1b9596229859ed35ae2ce5324b7ba891f. No tracked or staged modifications;
only the eight expected public 6.1A additions were untracked.

MILESTONE 6.1A VERIFICATION HARDENING: PASS.
The user installed Icarus. Actual compiler/preprocessor/elaborator/code-generator
and vvp version output is 12.0 (stable) (). No packages installed by the agent.
Verilator 5.032 (Debian 5.032-1), Yosys 0.52
fee39a3284c90249e1d9684cf6944ffbbcbb8f90, ccache 4.12.3, Python 3.14.4,
pytest 9.1.1 and cocotb 2.1.0 retained. Formal engine is Yosys SAT temporal
induction with built-in ezSAT/ezMiniSAT, not an external SMT solver.

Reviewed all eight public source files, formal assumptions and common replay.
No production RTL, numerical model, ABI, test stimulus, formal property, waveform
or physical evidence was changed. One genuine publication bug was corrected:
runner hashes() previously required HEAD==baseline, which would reject this
verification-only commit. It now requires baseline ancestry and still compares
all 151 frozen-file hashes. No baseline movement or hash exemptions. Public policy
explains this; no production behavior affected. Old runner/policy/report and user
PASS summary preserved in reports/git_hygiene/milestone6_1a/before-*.

Complete signoff runner rerun during closure exited 0. Tools, initial hashes,
baseline, strict lint, randomized reset, Verilator/Icarus cross-simulation,
formal, final hashes all PASS. Baseline:247 passed in104.38s. All four controlled
compact/HP tone/chirp tests remain exact for10000 samples each: zero I/Q/valid/
start/end mismatches, no tolerance, normalization or alignment correction.

Icarus execution independently confirmed in logs/XML, not just tool detection.
12 exact paired comparisons /24 simulator executions: two directed profiles and
five randomized seeds61201–61205 per profile. 94 directed transactions;
594 transactions per seeded vector including500 random extensions. All73396
clock-edge transcript rows match exactly, with no ignored fields. Common stimulus
and Python reference are identical across simulators. No simulator-specific RTL
workaround or warning suppression. Full waveform Icarus simulation not claimed.

Randomized campaign retained CSR seeds61101–61110 acrossfour configurations,
chirp seeds61101–61103 acrossboth profiles:46 runs/92 cocotb cases,644 reset
scenarios PASS. Additional replay has24 cases including12 Icarus runs. Thus116
signoff-specific cocotb testcase executions (70 executions of thetwo new test
functions plus46 repeated existing tests), versus104 before Icarus installation.
The pytest baseline remains247; no collection change or invented new test count.

Formal evidence rechecked:133 assertion instances,49/49 covers within24cycles.
Wishbone9assertions,k3 induction plus24cycle BMC; each of fourCSR profiles/kinds
31assertions,k2 induction. Invocation includes -seq4 -tempinduct -maxsteps12 and
base cases. Only first-edge reset is assumed; subsequent requests/data/reset/
busy/done arbitrary. Scope is protocol/control/atomicity/command/state, not
waveform arithmetic, ROM contents, full FPGA or analog/RF. Historical harness
failures and CSR BMC timeout remain documented, not silently erased.

Strict --Wall lint passes six core/wrapper/profile builds; no new suppressions
or unsupported-feature blackboxing. Register-generator --check passes. All151
baseline tracked files independently match both saved SHA256 and frozen Git
blobs, including14 production RTL files and all preserved physical captures/
metadata. No synthesis/P&R rerun: prior implementation evidence remains applicable
under unchanged source. No new timing or physical-validation claim.

Updated public docs/verification_policy.md and private
reports/milestone6_1a_verification_hardening.md from blocked to operational PASS,
retaining the first missing-tool failure as history and precise proof limitations.
Public commit scope: docs/verification_policy.md, scripts/run_verification_signoff.py,
verification/formal/{openrf_csr_formal,openrf_wb_formal}.sv,
verification/signoff/{cross_sim,formal,reset_stress,transactions}.py.
AGENTS.md, PROJECT_MEMORY.md, internal report trees, proof logs/netlists/witnesses,
transcripts, vectors, build/cache/virtual-environment files remain local/ignored.
.gitignore already covers generated output; no changes needed.

The open-rf-ip control and waveform verification flow no longer relies on
Verilator as a single simulation authority: randomized-reset testing,
independent Icarus cross-simulation, formal control-plane properties, exact
Python reference comparison, synthesis checks and preserved physical
evidence form the verification stack.

Executing the user-authorized local commit after final staged audit, title:
Milestone 6.1A: harden open-source verification flow
Git log/final response provide the authoritative resulting hash. Post-commit
validation will check the real descendant hash gate read-only and branch state.
No history rewrite, hardware access, CPU/firmware/RF feature work or push.
Next recommended milestone: Milestone 6.2 — VexRiscv simulation integration,
only with separate user authorization. Stop after the local commit; user pushes.

## 2026-10-06 — Milestone 6.2 source prerequisite stop

MILESTONE 6.2 VEXRISCV SIMULATION INTEGRATION: FAIL. No CPU integration started.
User explicitly authorized simulation integration, prohibited package installation,
hardware access, sudo, commit/push and required stopping if reproducible VexRiscv
RTL could not be obtained. Read AGENTS.md and complete memory first. All five
requested Git checks passed: clean master at
61e3a97dd9f35135cd6863784d31b17a358fbebf, equal to origin/master. No history change.

Actually reran .venv/bin/python scripts/run_verification_signoff.py: complete PASS,
exit0. Tools, initial/final hashes,247-test baseline,strict --Wall lint,randomized
reset/init,Verilator/Icarus cross-simulation and formal all PASS. Existing four
bus-controlled waveform cases each10000samples,all I/Q/valid/start/end mismatches0,
no alignment search.12 cross-simulator pairs PASS. Formal133assertion instances,
49/49covers PASS. These are existing control-plane results, not CPU evidence.
All151 frozen files/14production RTL files/physical evidence hashes PASS. Additional
HEAD comparison verifies all159tracked files unchanged. Prior physical evidence
and bitstreams not modified; ordinary ignored verification outputs regenerated.

Tool preflight:Verilator5.032,Icarus/vvp12.0,Yosys0.52 fee39a3284,nextpnr
0.11.1-31-g3edea68e,Oxide0.1,Python3.14.4,ccache4.12.3. GNU riscv64-unknown-elf
gcc/as/ld/objcopy/objdump unavailable. However a usable existing LLVM route was
proved:UbuntuClang21.1.8 plus Rust-distributed LLD22.1.8 and versioned LLVM
objcopy/objdump21.1.8. Temporary RV32I C probe compiled/linked/disassembled/converted
successfully with --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 and explicit
discovered --ld-path. Initial -fuse-ld=lld failed because ld.lld is off PATH; resolved
using existing Rust installation. No compiler installation needed. This probe is
not executed firmware/self-test. Optional Spike/QEMU/RISC-VGDB absent from PATH.

Official upstream audit pin:baf7dc82f855eddaf5b0a20a6802c526f127e38a,
https://github.com/SpinalHDL/VexRiscv,MIT Copyright(c)2016SpinalHDLcontributors.
Complete GitHub tree has no generated standalone CPU RTL; three custom-test .v
files are firmware hex memory images, not Verilog CPU modules. Other .v files are
board wrappers. Official releases API empty. No local VexRiscv snapshot found.
Candidate GenSmallestNoCsr.scala inspected:RV32I intent,reset0x80000000,simpleiBus/
dBus,noM/C/caches/MMU/CSRtraps,regfileSYNC/zeroBootfalse,lightshifter,no bypass.
NOT generated or finally selected. build.sbt pinsSpinalHDL1.13.0/Scala2.12.18.
Java25 exists but sbt/Scala/mill/coursier and required cached generator jars absent.
No generator packages downloaded/installed under user's hard limit. Official
read-only source/network retrieval succeeded after approved sandbox DNS retries.

Blocker:provide a generated small VexRiscv RTL snapshot with exact official
commit/configuration/generation/dependency provenance and MIT notice, or user
prepares the pinned generation toolchain separately. Then resume source audit
and integration. No alternative CPU or unproven/random snapshot substituted.
Do not beginMilestone6.3. FinalCPUISA/resetvector/ROMRAMsizes/memorymap/CSRbase/
adapter/firmwareSHA unspecified; candidate above is not implementation evidence.
CPUselftest,ABIprobe,atomic64-bit,Verilator,Icarus,cross,reset,separate10k waveforms,
pause/polling/negative tests,integrated lint/synthesis/LIFCLresources/Fmax all NOTRUN.
No physical CPU execution. No FPGA/USB/FTDIaccess,programming,sudo,install,commit/push.

Added ignored reports/milestone6_2_vexriscv_simulation_integration.md and evidence
reports/vexriscv_preflight/:officialsourceaudit/license,toolchainprobe,versions,
copied6.1Aresults,trackedhashes. Modified only this private memory apart from
ordinary ignored signoff artifacts. No public source or integration runner added
because mandatory source gate stopped work. Git remains clean; memory not staged.


## 2026-10-07 — Milestone 6.2A generation attempt: Java compatibility FAIL

Read AGENTS.md and complete memory; initial clean master and origin/master both
61e3a97dd9f35135cd6863784d31b17a358fbebf. Recorded159tracked hashes before changes.
Actually reran .venv/bin/python scripts/run_verification_signoff.py: completePASS,
exit0;247tests,strictlint,randomizedreset,crosssim,formal133assertions/49covers,
four10000samplewaveforms allfivefields0mismatch,initial/final protectedhashesPASS.
Copied results to reports/vexriscv_generation/baseline_before. All159tracked files
also hash-identical at finish. No production/model/ABI/physical evidence edits.

Official HTTPS VexRiscv clone verified detached/clean at exact
baf7dc82f855eddaf5b0a20a6802c526f127e38a; commit2026-09-24T20:21:39+02:00,
subject Merge pull request #480 from rvodden/smp-cluster-mstatush.
MIT copyright2016SpinalHDLcontributors; exactLICENSEsha256
230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760.
Inspected README/build.sbt/build.sc/project/demo generators and nativebusdefinitions.
Selected unmodified GenSmallestNoCsr:RV32I/littleendian/reset0x80000000/simpleiBus
anddBus,noCPUCSR/caches/MMU/debug/interrupts. ExternalMMIO viable in principle;
NoCsr does not prevent open-rf-ip externalCSR. No trap handling,regfilezeroBootfalse:
futurefirmware must initialize its state and use supported aligned accesses.
Generatedtop/ports/resetpolarity still unverified. No generatedRTL orYAML exists.

SBT path pins1.6.0,projectScala2.12.18,SpinalHDLrelease1.13.0; no snapshot/floating
source dependency declared. Mill alternative usesScala2.11.12/Spinal1.12.0 and was
not selected. Bootstrapped officialSBT1.6.0 archive from
https://github.com/sbt/sbt/releases/download/v1.6.0/sbt-1.6.0.tgz
SHA256639db170f6510d0f885ff40054644e0ec85bb836f9a09038e6bf4e4f6271bacc;
launcherjarSHA256627ddd9b3524369edaf891577a0c59e8bf70e783f751c12f4be779663ad29844.
Onlyignoredlocal tools/cache; no systeminstallation,arbitraryshellinstaller,Java
change orupstreamsourceedit. MavenCentralHTTPS pinnedlauncher dependencies resolved
following approved sandboxnetworkretry. License/notice retained with local tool.

ActualJava25.0.4.1 Ubuntu; javac command unavailable thoughjdk.compiler moduleexists.
GenerationA command java withlocalcacheproperties -jar sbt-launch.jar
'runMain vexriscv.demo.GenSmallestNoCsr' failedexit1 whileSBTloadsbuild.
SBT's internalScala2.12.15 throws 'bad constant pool index: 0 at pos: 49428', then
'Could not initialize class sbt.internal.parser.SbtParser$'. VexRiscvcompile and
Spinaldependencyresolution not reached. Full command/log retained under
reports/vexriscv_generation. User's explicitJava incompatibility STOP honored.
No automatictoolversionupgrade oralternatecore. Recommenduser supplieslocalJDK17;
officialScala compatibility listsSBT1.6.0/Scala2.12.15 as supportingJDK17.
Completegeneration onJDK17 still needs testing; not claiming guaranteedPASS.

MILESTONE6.2A VEXRISCV RTL SNAPSHOT:FAIL. GenerationB/rawcmp/canonicalhash/bytes/lines
NOTAVAILABLE; CPUVerilator/Icarus/Yosys andresourcesNOTRUN. Post-addition6.1Asignoff
NOTRUN because stoppedbefore anypublicsnapshot/toolingaddition; initialsignoffPASS
andfinal159filehashauditPASS separately. NoCPUcorrectness/firmware/physicalclaim.
Normalusers are intended to consumevendoredRTL withoutgenerator; no suchsnapshot
is ready yet. Do notresume6.2 untilJava prerequisite andall6.2Agates are resolved.

Addedprivate reports/milestone6_2a_vexriscv_rtl_snapshot.md and ignoredgeneration
workspace/cache/logs/audits/attempthelper; updatedonlythismemory outsideignored
artifacts. Publicfilesadded/modifiedNONE; no staging/commit/push/tag/hardware/sudo/
firmware/CPUCSRintegration. Next:user-managedJDK17 preparation,thenresume6.2A.


## 2026-10-07 — 6.2A continuation stopped at environment preflight

Read AGENTS.md and all 2130 existing PROJECT_MEMORY.md lines completely.
User reports selecting JDK17, but the agent shell does not inherit that selection.
Actual requested command results:
- echo $JAVA_HOME: empty (unset).
- java -version: openjdk 25.0.4.1, build25.0.4.1+1-1-26.04.4-Ubuntu.
- javac -version: javac17.0.20.1.
- which java: /usr/bin/java.
- which javac: /usr/bin/javac.

MILESTONE 6.2A VEXRISCV RTL SNAPSHOT: FAIL. Explicit user STOP gate honored:
no generation retry, dependency changes, Java configuration changes, installation
or sudo. No JDK17 generation evidence exists. Previous Java25 parser failure
and its logs remain preserved. Next required action: make JAVA_HOME=
/usr/lib/jvm/java-17-openjdk-amd64 and Java17 selection visible in the agent's
execution environment, then repeat environment preflight before generation.

Git status/status--short/rev-parseHEAD/branch-vv confirm clean master at
61e3a97dd9f35135cd6863784d31b17a358fbebf, synchronized with origin/master.
Pinned upstream baf7dc82f855eddaf5b0a20a6802c526f127e38a and generator
vexriscv.demo.GenSmallestNoCsr remain the prior selection; no new source audit.
RV32I/little-endian/reset0x80000000/simple instruction/data buses remain source
intent only. Generated top/ports/polarity and final suitability unconfirmed.
A/B hashes, cmp, canonical hash/bytes/lines unavailable; CPU Verilator/Icarus/
Yosys checks and synthesis statistics NOT RUN. Existing6.1Asignoff NOT RERUN
because the environment STOP precedes generation; earlier PASS is historical.
Only private report and memory updated; no public files added/modified.
Production RTL/CSR ABI/Wishbone/evidence untouched. No generated RTL edited,
hardware access, firmware/CSR integration, staging, commit, push or tag.


## 2026-10-07 — Explicit JDK 17 PASS; generation retry exits 2

Read AGENTS.md and all 2162 prior PROJECT_MEMORY.md lines completely.
The user's explicit per-command Java selection supersedes the inherited-environment
gate above. Default-shell JAVA_HOME/Java selection is no longer a milestone blocker.
No global Java configuration change is required or made.

All three requested explicit env checks passed: JAVA_HOME is
/usr/lib/jvm/java-17-openjdk-amd64; java and javac resolve from its bin directory;
both report 17.0.20.1. Runtime build: 17.0.20.1+1-1-26.04-Ubuntu.
Pinned generation-A checkout remains clean at
baf7dc82f855eddaf5b0a20a6802c526f127e38a; build declares SBT 1.6.0,
Scala 2.12.18 and SpinalHDL 1.13.0.

Retried the exact saved Java/SBT argument list, prefixed with env JAVA_HOME and
PATH selecting the checked JDK17, using the existing local cache environment and
generation-A working directory. Actual invocation and full combined stdout/stderr:
reports/vexriscv_generation/generation-A-jdk17-command.json
reports/vexriscv_generation/generation-A-jdk17.log
Process exited 2; log is zero bytes. Exit status also saved in
generation-A-jdk17-exit.json. No SBT welcome, parser diagnostic or generation
success output was captured. Cause of this new silent failure is unknown.
Earlier Java25 logs preserved. The earlier parser error did not appear, but
resolution is NOT established because this retry supplied no SBT execution evidence.

MILESTONE 6.2A VEXRISCV RTL SNAPSHOT: FAIL. User's new-failure STOP honored;
no speculative dependency changes or further generation retries. Generation B,
reproducibility comparison, canonical RTL/LICENSE/PROVENANCE/helper publication,
CPU parse/elaboration/synthesis and post-addition 6.1A signoff NOT RUN.
No new CPU synthesis statistics or functional verification result.
All 159 previously tracked file hashes match the saved starting inventory;
audit saved in reports/vexriscv_generation/jdk17-retry-audit.json.
No production RTL or tracked physical evidence changes. Public Git status clean.

Changed only private report/memory and added private command/log/exit/audit files.
No staging, commit, push, hardware access, firmware/CSR integration, sudo,
package installation, Java alternatives or shell/global configuration edits.
Next recommended step: diagnose the silent exit 2 from the explicitly selected
JDK17 launcher invocation before another generation attempt. Keep pinned versions.

## 2026-10-07 — Milestone 6.2A final snapshot closure PASS

MILESTONE 6.2A VEXRISCV RTL SNAPSHOT: PASS. This supersedes earlier Java25,
environment inheritance and empty-log exit-2 FAIL statuses, retained as history.
Read AGENTS.md and complete prior memory; started clean master at
61e3a97dd9f35135cd6863784d31b17a358fbebf. No Git mutation or hardware access.
User manually diagnosed JDK17/SBT and reported two successful generations.
No generation repeated in closure. Previous wrapper exit-2 root cause remains
unproven; manual generation resolves the blocker, not that historical diagnosis.

Independently executed sha256sum, cmp (exit0), wc -lc on generation A at
reports/vexriscv_generation/work/upstream/VexRiscv.v and generation B at
reports/vexriscv_generation/work/generation-B/VexRiscv.v. Each134457bytes/2520lines,
SHA2560929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
A official HTTPS upstream origin, B local clean clone of A, both exact revision
baf7dc82f855eddaf5b0a20a6802c526f127e38a, tracked source unchanged. B's local origin
initially failed the helper's intentionally strict direct-HTTPS-origin check;
separate origin-chain audit passes, no upstream source/config changes made.

Generator vexriscv.demo.GenSmallestNoCsr; operator JDK OpenJDK17.0.20.1/SBT1.6.0.
Explicit java/javac17.0.20.1 checked again without launching SBT. Project Scala
2.12.18 and SpinalHDL1.13.0 from pinned build and local compile classpath;
generated RTL header runtime git head d9d72474863badf47d8585d187f3e04ae4749c59.
Official SBT1.6.0 launcher hash verified; no install/global Java edits. Exact
reproducible task/command documented publicly, while successful manual ancillary
shell flags were not archived and are not claimed as independently observed.

Public additions (all untracked, NOT staged):
third_party/vexriscv/VexRiscv.v,LICENSE,PROVENANCE.md,.gitattributes;
scripts/regenerate_vexriscv.py.
Canonical rawRTL copied fromA without any edits, hash exactly as above.
Exact MIT LICENSE copied from pinned Gitblob/check-out, SHA256
230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760.
Per-directory attributes preserve raw RTL/license bytes across platforms.
Regeneration helper enforces pin/official source/JDK17/launcherhash, creates fresh
ignored clone/cache/logs, compares SHA and rawbytes, reports PASS/FAIL, never
writes canonical. --help and --check A/B PASS; corrupted temporaryRTL rejected
exit1 as expected; syntax/source/JDK/launcher checksPASS. New helper regeneration
path NOT executed, per no-repeat instruction. Normal builds need no Java/Scala/
SBT/SpinalHDL/network. No normal source manifest/build changes.

Generated top VexRiscv, rising-edge clk, active-high asynchronous reset;
explicit PC reset0x80000000. 32x32 regfile with no zeroBoot. RV32I integer target,
littleendian proven from lane selection/store data/masks and source decoders;
no M/A/C/F/D/Zicsr/CPU CSR/privileged trap/debug/interrupt/cache/MMU features.
Not ISA compliance certification: ECALL/EBREAK trap environment unavailable.
FENCE/FENCE.I empty decoder actions; no self-modifying-code guarantee.
Illegal-instruction catch disabled; warning acceptable for controlled bare-metal
polling only. M6.2 must use -march=rv32i -mabi=ilp32 on ALL startup/libs/code,
audit final disassembly, avoid unsupported instructions/trap-based runtimes,
initialize used state, enforce alignment and handle bus faults outside CPU.
No feature enabled to silence warning. No CPU/firmware executed.

All18 top ports inventoried in public provenance/internal report. IBusSimple:
32-bit bytePC, valid/ready command, valid/error/32-bit instruction response with
no backpressure, minimum1cycle, ordered response per accepted request; unaccepted
fetch may withdraw onflush, accepted requests must still complete. pendingMax7
is an upper bound, external memory can serialize. DBusSimple: valid/ready,
wr,32-bit byteaddress/data,2-bit size,4-bit lane mask; rsp_ready is INPUT read
completion, not CPU ready output; rsp_error unused; 32-bit aligned readword.
Byte/half stores replicate low8/16bits; mask1/3/15 shifted by lowaddress.
No write-response channel: future adapter must own/complete stores at acceptance,
serialize/order accesses, return loads at least nextcycle, translate full32-bit
address to existing16-bit BYTE CSR offset (not upstream WORD Wishbone address).
CPU-only architecture suitability YES: external instruction ROM/RAM and external
data decoder/Wishbone adapter require NO VexRiscv.v edits. No integration added.

Actual CPU checks on canonical RTL:
Verilator5.032 initialstrict --Wall exit1 for79warnings: DECLFILENAME1,
UNUSEDSIGNAL77,WIDTHTRUNC1. Reviewed --Wall -Wno-fatal run parse/elaborationPASS0,
all diagnostics retained, no bbox/RTL edits. Width warning33->32 atline677 is
intentional rightshift: result {SRA&&sign,operand[31:1]}, discards extensionbit.
Unused generated debug/metadata/disabledfeature/error wires and helper module
filename warning accepted; no semantic blockers. Error/trap limits documented.
Icarus12.0 -g2012 -Wall -s VexRiscv parse/elaborationPASS0,no diagnostics.
Yosys0.52 read/hierarchy/proc/check-assert/coarse/fine generic synthesis/check
PASS0,no warnings. Hierarchy5697leafcells/1586FFbits/2450muxes,zero mappedmemories.
Coarse306leafcells, one32x32regfile (2synchronousreads/1write), five$alu and
two$macc_v2 with NPRODUCTS0; zero multipliers/dividers. No LIFCL mapping/timing.
Optional reset-smoke omitted; these are structural checks, not ISA verification.

Actually reran .venv/bin/python scripts/run_verification_signoff.py after adding
snapshot/helper: completePASS,exit0. Baseline247passed98.66s; strictlintPASS,
randomizedresetPASS,12Verilator/Icarus control-plane pairsPASS; formal133assertion
instances/49of49coversPASS. Four10000sample waveform comparisons haveallfive
I/Q/valid/start/end mismatchcounts0, noalignmentsearch. Initial/final151frozen
hashesPASS. Additional audit all159tracked files byte-identical toHEAD and all
170protected startinghashes unchanged (14productionRTL,originalphysicalCSV/BIN,
existingbitstreams). NCO/chirp/CSRABI/Wishbone/physicalevidence untouched.

Updated private reports/milestone6_2a_vexriscv_rtl_snapshot.md with final result,
full interface/suitability/warning/tool/statistics/signoff evidence and preserved
all previous failure history. Closure logs/commandJSON/netlists/audits/copied
signoffresults under reports/vexriscv_generation/closure remain ignored. This
memory private/ignored/unstaged. Final requested Git checks recorded there;
tracked diff empty; fivepublicnewfiles uncommitted. No gitadd,commit,push,tag,
release,CPUCSRintegration,firmwareintegration,hardwareaccess/programming.
Next recommended step: Milestone6.2 simulation integration with unchanged pinned
CPU and separately verified native-bus adapter/firmware; no automatic integration
performed in6.2A. Prior physical/numerical evidence remains valid.


## 2026-10-08 — Milestone 6.2A local commit verification

The user explicitly authorized one local commit with the prescribed title/body;
no push, tag, release, or Milestone 6.2 integration is authorized by this closure.
Read AGENTS.md and all 2304 existing PROJECT_MEMORY.md lines before work.
Starting master and origin/master both resolve to
61e3a97dd9f35135cd6863784d31b17a358fbebf, with no tracked/index changes.
Fully reviewed the five public files: third_party/vexriscv/VexRiscv.v, LICENSE,
PROVENANCE.md, .gitattributes, and scripts/regenerate_vexriscv.py. No public edits
were needed; full prospective diff additions independently matched reviewed bytes.

Canonical SHA256 remains
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c,
134457 bytes / 2520 lines. Both preserved A/B files compare byte-for-byte to it
(cmp exit 0). No regeneration occurred. Per-directory -text attributes preserve
raw RTL and LICENSE bytes. Official upstream origin/revision and exact pinned
LICENSE bytes verified. Pin baf7dc82f855eddaf5b0a20a6802c526f127e38a;
generator vexriscv.demo.GenSmallestNoCsr; operator-confirmed OpenJDK 17.0.20.1,
SBT 1.6.0, Scala 2.12.18, SpinalHDL 1.13.0/runtime
 d9d72474863badf47d8585d187f3e04ae4749c59. RV32I, little endian, reset0x80000000,
IBusSimple/DBusSimple. No illegal-instruction catch, traps/CSR/debug/interrupts,
cache/MMU/FPU/hardware multiply/divide. Firmware must later enforce rv32i/ilp32
and audit final disassembly. External ROM/RAM and future Wishbone/CSR adapter
remain architecturally suitable without editing CPU RTL; no integration begun.

Actual fresh checks on the canonical file, all exit 0:
- python3 scripts/regenerate_vexriscv.py --check third_party/vexriscv/VexRiscv.v:
  PASS; --help also passed. Official source/JDK selection/launcher hash checks,
  isolated work area, expected hash and no-overwrite behavior audited. Full
  generation through this helper remains intentionally untested in this closure.
- Verilator 5.032 --lint-only --Wall -Wno-fatal --top-module VexRiscv: PASS;
  retained 1 DECLFILENAME, 77 UNUSEDSIGNAL, 1 WIDTHTRUNC, identical to documented
  generated-code diagnostics. Intentional 33-to-32-bit shift truncation reviewed;
  no semantic blocker, blackboxing, warning suppression or RTL edit.
- Icarus 12.0 -g2012 -Wall -s VexRiscv: PASS, no diagnostics.
- Yosys 0.52 read/hierarchy/proc/check -assert/coarse/fine synthesis/check -assert:
  PASS. 5697 generic leaf cells, 1586 FF bits; one 32x32 register-file memory
  before mapping, no memories afterward; five $alu and two $macc_v2 with zero
  products, no multipliers/dividers. Not LIFCL mapping or ISA verification.
- .venv/bin/python scripts/run_verification_signoff.py: complete PASS, exit 0.
  247 baseline tests, strict lint, randomized reset, Verilator/Icarus cross-sim,
  formal 133 assertion instances and 49/49 covers. Four waveform cases each
  10000 samples, all I/Q/valid/start/end mismatch counts zero.
- Initial/final signoff 151 frozen hashes PASS; separate all-170 protected file
  manifest unchanged, including 14 production RTL files and physical evidence.

Security scan of exact five public files found none of OPENAI_API_KEY, API_KEY,
TOKEN, PASSWORD, SECRET, Bearer, Authorization:, or the machine-specific home
path. All existing production RTL, NCO/chirp, CSR ABI, Wishbone behavior and
physical captures/bitstreams unchanged. No firmware, CPU/CSR integration,
physical CPU execution or hardware access. Full logs, netlists, command records,
protected/public hash inventories and copied signoff results are private under
reports/git_hygiene/milestone6_2a/. AGENTS.md, PROJECT_MEMORY.md, reports,
generation workspaces, caches, logs and build outputs remain excluded from Git.
Prior Java 25 failure, environment inheritance failure, wrapper exit-2 failure,
manual JDK17/SBT diagnosis and successful deterministic A/B history are preserved
above/below; the technical result remains PASS. Commit result recorded separately
once created and audited. Next step after closure: user-approved push only;
Milestone 6.2 has not started.


### 2026-10-08 — Local commit COMPLETE (post-commit audited)

Created d406f82da12f27f348a40dedba3118f7c828bd73 on master with exact title
`Milestone 6.2A: pin reproducible VexRiscv RTL` and the user's exact body.
Only the five audited public additions were committed: 2917 insertions,
0 deletions. Full staged diff was saved and every added byte checked against
fully reviewed file contents and index blob hashes. git diff --cached --check
passed. Sandbox .git writes required escalation; user-authorized explicit add
and commit completed successfully. No amend or history rewriting.
Post-commit status/log/show/rev-parse checks PASS: parent is required baseline,
master exactly one commit ahead and zero behind origin/master, clean working
tree/index. All committed public hashes match the reviewed manifest, canonical
RTL remains raw and unmodified, all 170 protected hashes unchanged, every old
tracked file unchanged between parent and commit. Private report/memory, AGENTS,
logs/caches/checkouts/netlists/simulation outputs excluded. Audit evidence:
reports/git_hygiene/milestone6_2a/post_commit_audit.json and staged.patch.
Technical checks and existing 6.1A signoff remain PASS as recorded above.
No push, tag, release, CPU/CSR or firmware integration, or hardware access.
Next action: user-approved push to origin; do not start Milestone 6.2 implicitly.
MILESTONE 6.2A GIT COMMIT: COMPLETE.


## 2026-10-08 — Milestone 6.2 restart: acceptance-contract clarification required

MILESTONE 6.2 VEXRISCV SIMULATION INTEGRATION: FAIL (pre-integration stop).
Read AGENTS.md completely and all 2387 prior PROJECT_MEMORY.md lines first.
Requested Git status/status --short/rev-parse/log -5/branch -vv all pass:
clean master at d406f82da12f27f348a40dedba3118f7c828bd73, equal to origin/master,
exact title Milestone 6.2A: pin reproducible VexRiscv RTL. No Git mutation.
Pinned canonical CPU SHA256 independently rechecked:
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
Read complete public provenance and control-plane ABI documentation.
Pin baf7dc82f855eddaf5b0a20a6802c526f127e38a, GenSmallestNoCsr, RV32I,
little endian, reset0x80000000, IBusSimple/DBusSimple and documented absent
CPU features are unchanged. The historical missing-CPU-source blocker is resolved
by 6.2A; it is not the present blocker.

Current blocker: user section17 mandates compact tone COMMIT then START while
sections7/43 require unchanged existing CSR ABI/production behavior, and section4
requires STOP on contradictory or unclear requirements without substituting tests.
docs/control_plane.md:190-193 explicitly says START is supported only for chirp;
tone START sets BAD_COMMAND and tones use RUN_ENABLE directly.
rtl/control/openrf_csr_core.sv:49-54 confirms CMD_START always adds
ERR_BAD_COMMAND for ENGINE_KIND==0; lines112-121 permit start_o only with no
command errors. Thus a successful tone COMMAND.START cannot be the trigger in
the existing tone build. A zero-step chirp is a different compiled engine/test;
it was not silently substituted for the required tone flow.

Required clarification: authorize compact/high-purity tone tests to configure,
COMMIT while stopped, then start via RUN_CONTROL.RUN_ENABLE=1, with COMMAND.START
reserved for chirp and tone START checked as BAD_COMMAND in negative tests.
This preserves ABI1.0 and all existing waveform RTL. No implementation begun.

Stopped upon this verified contradiction, before baseline signoff/toolchain audit;
no new signoff, compiler probe, firmware build or CPU execution is claimed.
Previous 6.1A/6.2A results remain historical PASS only. Current CPU self-test,
ABI/SCRATCH/MMIO,atomic64,Verilator/Icarus integration/cross-sim,randomized init,
all four10000-sample CPU waveform cases,pause/status/negative tests,adapter formal,
integration lint,generic synthesis and LIFCL fit/timing are NOT RUN.
Firmware SHA/memory map/ROM/RAM sizes/resources/Fmax: not defined or measured.
Intended compiler flags remain --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32;
compiler/linker versions were not re-audited in this stopped attempt.
All170 protected file hashes independently match the6.2A inventory, including
production RTL and physical evidence. No public files added/modified, no CPU RTL
edit or regeneration. Updated only this private memory and internal milestone
report; no staging,commit,push,tag,hardware access,sudo or package installation.
Next step: resolve the tone-start acceptance wording, then restart with the full
baseline signoff before any integration. Milestone6.3 must not begin.


## 2026-10-12 — Milestone 6.2 resume: baseline policy gate FAIL

Read AGENTS.md and complete 2435-line prior PROJECT_MEMORY.md before changes.
User resolved the tone control contradiction: normal compact/HP tone uses shadow
configuration -> COMMIT -> RUN_ENABLE; compact/HP chirp additionally uses START.
Tone START must remain BAD_COMMAND with active configuration unchanged and no
start action. This supersedes the 2026-10-08 acceptance wording blocker only.

Actual starting state differs from the saved clean-state handoff: HEAD/master/
origin/master remain d406f82da12f27f348a40dedba3118f7c828bd73, tracked/index clean,
but 12 untracked integration files already exist: docs/vexriscv_integration.md;
firmware/{control.c,link.ld,openrf.h,selftest.S,start.S}; rtl/cpu/
{openrf_cpu_memory.sv,openrf_dbus_wishbone.sv,openrf_vexriscv_system.sv};
scripts/{build_vexriscv_firmware.py,run_vexriscv_signoff.py};
verification/cpu/system_test.py. They were inspected and preserved without edits.
Their origin and prior execution are not established by this session.

Actually executed .venv/bin/python scripts/run_verification_signoff.py, exit 1.
It stopped in tools() at its repository invocation-policy audit, before regression:
scripts/run_vexriscv_signoff.py:30 contains blanket Verilator -Wno-fatal.
The existing auditor rejects -Wno- options and explicitly reports that this
requires review. No audit bypass, policy relaxation, generated CPU edit or
production RTL change was made. This is a verification-policy gate failure,
not a newly discovered waveform/ABI contradiction or numerical RTL mismatch.
The CPU-only 6.2A reviewed nonfatal lint history does not make the current
whole-integration invocation pass the unchanged 6.1A policy audit.

MILESTONE 6.2 VEXRISCV SIMULATION INTEGRATION: FAIL / stopped at baseline gate.
No firmware build/execution, CPU waveform test, tone START negative test,
new regression, formal, synthesis, placement/routing or timing run is claimed.
The existing untracked firmware spells the corrected tone/chirp sequences and
contains a tone START negative case; source inspection is NOT test verification.
The original detailed M6.2 prompt is absent from the current conversation; asked
for it to confirm the remaining hard-FAIL requirements and deliverables.

Read-only preservation audit: all 164 tracked files byte-identical to HEAD;
all 170 protected source/evidence hashes match the 6.2A manifest. Canonical CPU
SHA256 remains 0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
ABI1.0, docs/control_plane.md, all production waveform/control RTL and physical
evidence remain unchanged. No hardware access, installation, Git mutation,
commit/push or Milestone6.3. Only private report/memory/evidence updated.

Evidence: reports/vexriscv_integration/resume_preflight_2026_10_12/
{openrf-m62-baseline.log,signoff_results.json,tool_versions.json,
preservation_audit.json}. Prior results elsewhere are historical, not rerun.
Next: resolve the new runner's warning handling against the existing strict
signoff policy, confirm original M6.2 requirements, then rerun complete baseline
before integration. Do not alter frozen behavior to pass an acceptance test.


## 2026-10-12 — Warning-policy correction: new warning class STOP

Read AGENTS.md and all 2485 prior memory lines. User authorized auditing preserved
M6.2 work, removing blanket nonfatal warnings, and narrowly scoped third-party
waivers only after current output review; any new warning class requires STOP.
Inventoried/backed up all 12 existing untracked files and generated no-index
addition diffs under reports/vexriscv_integration/warning_policy_resolution/.
Per-file purpose/review inventory is in report.md; originals retained in before/.

Existing policy auditor scans .py/.sv/.sh for -Wno- and rejects -Wno-fatal.
Removed blanket flag from scripts/run_vexriscv_signoff.py; did not change 6.1A
runner/policy. Unwaived integration lint first found syntax errors because
mailbox is an SV keyword. Renamed the new signal to mailbox_o in
rtl/cpu/openrf_cpu_memory.sv, rtl/cpu/openrf_vexriscv_system.sv and the observer
verification/cpu/system_test.py. Four existing untracked files edited total.
No deletion/wholesale overwrite; original snapshots and failures preserved.

Canonical strict lint exit1: DECLFILENAME1, WIDTHTRUNC1, UNUSEDSIGNAL77.
Current diagnostics inspected independently. After syntax correction compact-tone
integration lint exit1 introduced TIMESCALEMOD on 12 production modules/package:
CPU has explicit timescale, those modules do not. Diagnostic command omitted
--timescale; existing cocotb runner specifies (1ns,1ps). This may be resolvable by
consistent default timescale, but explicit new-class STOP honored without retry
or waiver. No waivers used, no warning relaxation or semantic blackboxing.
Project-owned RTL remains strict; integrated lint has not passed.

Baseline signoff NOT RERUN because new-class stop precedes completion of warning
handling. CPU integration verification NOT allowed to resume; firmware build,
boot/selftest/MMIO/waveform/negative/crosssim/reset/formal/synthesis/implementation
NOT RUN. No CPU tone START rejection verification or numerical PASS claimed.
Tone COMMIT->RUN_ENABLE; chirp COMMIT->RUN_ENABLE->START remain authoritative.
ABI1.0 unchanged; all170 protected hashes match; tracked diff empty; CPU SHA256
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c unchanged.
Git diff--check passed. No hardware/sudo/install/staging/commit/push/tag.

Detailed report/logs/commands/inventory/final_audit.json in
reports/vexriscv_integration/warning_policy_resolution/.
Next: review TIMESCALEMOD resolution with explicit default simulation timescale,
then narrow third-party warning handling, complete baseline PASS before CPU work.
MILESTONE6.2 remains FAIL/stopped; warning-policy correction incomplete.

## 2026-10-12 — Timescale resolved, baseline PASS, CPU observer comparison STOP

Read AGENTS.md and all 2527 prior memory lines before continuation. Preserved all
12 preexisting untracked M6.2 files and their prior audit snapshots. No production
waveform/control RTL, canonical CPU, ABI, or baseline verification policy edits.

Canonical VexRiscv.v line5 declares `timescale 1ns/1ps. Installed Verilator5.032
help and /usr/share/doc/verilator/html/exe_verilator.html document --timescale
<timeunit>/<timeprecision> as the default for modules lacking a declaration.
All15 project-owned integration sources lack local time declarations/procedural
delays; cocotb already drives explicit5ns half-periods. Used --timescale 1ns/1ps
for lint, retained equivalent cocotb timescale for simulation; no override option,
production directives, clock/delay changes or warning suppression for TIMESCALEMOD.
Four unwaived elaborations each produced exactly DECLFILENAME1, WIDTHTRUNC1,
UNUSEDSIGNAL77, exclusively canonical CPU; TIMESCALEMOD disappeared.

Created verification/cpu/vexriscv_waivers.vlt with79 reviewed file/class/line-scoped
third-party waivers, under the user's prior explicit authorization. Documented
each class and safety rationale in docs/vexriscv_integration.md. No own RTL waiver,
blanket downgrade or blackboxing. Existing6.1A policy rejects -Wno- switches in
audited script/RTL extensions; -Wno-fatal stays removed and policy stays unchanged.
Modified new CPU runner to use explicit time default, pinned-CPU hash checks and
four strict lint configurations. --stage lint PASS exit0, zero residual warnings.
Audited mailbox_o against original snapshots: exact local identifier replacement
in two new modules/observer only; no behavioral or ABI change.

Ran .venv/bin/python scripts/run_verification_signoff.py: PASS exit0. All247 tests,
strict lint, randomized initialization/reset, Verilator/Icarus cross-simulation,
formal133 assertion instances and49 covers, four10000-sample exact comparisons,
and170 protected hashes PASS. Snapshot of baseline evidence under
reports/vexriscv_integration/timescale_resolution/baseline/.
This prerequisite PASS authorized resuming CPU integration.

Ran new runner --stage firmware: PASS exit0. Clang/LLVM21.1.8 and LLD22.1.8,
RV32I/ILP32;572 linked instructions audited, no unsupported instruction found.
Two builds reproducible;2288-byte payload in4096-byte ROM,1024-byte RAM.
ELF SHA256 fdc213c9a5de8cc07b215716fe4849437a6d32665900800a5dbd08262998433d.

First compact-tone Verilator test failed at0ns: dotted VPI lookup returned a
HierarchyArrayObject. Preserved logs, corrected only observer scope traversal to
resolve components individually. Added explicit cocotb XML failure checks to new
runner, so missing PASS JSON no longer masks the primary test failure.
Second invocation ran to33885ns then FAILED at system_test.py WB-data comparison:
actual17 (0x11), expected0. Stopped integration without relaxing the assertion.
Read-only inspection: ControlPlane.tick returns data0 for writes, whereas frozen
openrf_wb_slave captures CSR readback for every successful execution (including
writes), and CSR exposes shadow values independently of write enable. The new
observer unconditionally compares both. This is evidence of an observer contract
assumption; the failing transaction itself was not saved by the original harness,
so no specific address or complete root-cause/CPU PASS is claimed.

No successful CPU acceptance JSON, full tone/chirp waveform/negative-test PASS,
CPU Icarus/cross-simulator/reset/formal/synthesis/implementation result, or final
post-integration baseline signoff is claimed. Tone firmware uses COMMIT->RUN_ENABLE;
chirp firmware uses COMMIT->RUN_ENABLE->START. Tone START negative test is present
but NOT fully verified by this interrupted run. ABI1.0 remains unchanged.
No hardware/sudo/staging/commit/push/tag. Full runner still deliberately fails
--stage all until the remaining mandatory stages are implemented.

Evidence: reports/vexriscv_integration/timescale_resolution/ (manual excerpts,
unwaived lint logs, baseline snapshot, firmware log, preserved first hierarchy
failure, final CPU failure and report). M6.2 remains FAIL/stopped. Next: review
the new observer's write-response assumption against frozen ABI/RTL, then resume
only under the user's hard-failure resolution; never alter verified behavior.

## 2026-10-12 — Write-response observer corrected; new pause assertion STOP

Read AGENTS.md and all2592 prior memory lines completely (re-read bounded chunks
where initial combined output truncated). Git tracked/index state clean; preserved
all existing untracked M6.2 work. User authorized establishing the signed-off
write-response contract and correcting only the new observer, with a fresh STOP
on any subsequent mismatch.

Read frozen control_plane.md, Wishbone slave/CSR RTL, ControlPlane model, Bus
scoreboard, bus/atomicity tests, Wishbone/CSR formal properties and6.1A common
replay/reset/vector code. Contract conclusion: categoryD at the architectural
successful-write interface. ABI defines read values, write effects and ACK/ERR;
frozen Bus.access line84 explicitly compares data only for successful reads.
Model write data0 is a placeholder, not a bus requirement. At implementation
level the adapter always registers error?0:pre-edge CSR readback; formal
p_response_data line49 proves this irrespective of WE. Existing cross-simulator
transcripts compare the raw implementation data too. These layers are consistent;
no frozen model/RTL/test/formal/policy changes are needed or made.

Instrumented the new observer without changing its failing assertion, then ran
exact original command --stage simulation --sim verilator --hp0 --kind0 (actual
CLI uses separated arguments). Reproduced FAIL at33885ns/zero-based cycle3388.
Saved original_failure.json and reproduction XML/log under
reports/vexriscv_integration/write_response_resolution/.
CPU accepted atcycle3385: address0x40000028, write0x19999999, mask0xf.
CSR executes cycle3387: offset0x0028 NCO_PHASE_INC_LO. At failure CYC/STB/WE=1,
ACK1/ERR0, slave rdata0x11; pre-execution CSR readback0x11, postexecution
readback0x19999999, model-return placeholder0. Earlier firmware wrote decimal17
to this shadow word. Frozen RTL correctly returned old readback; new observer
assumption caused the mismatch, not a demonstrated production RTL fault.

Changed verification/cpu/system_test.py only among executable preexisting files:
store request identity with pending completion; verify WB payload stable and owned
by one accepted CPU request each asserted cycle; preserve CSR execution matching
and duplicate completion rejection. Shared new wishbone_observer.py compares
address/WE/write data/SEL/CYC/STB/ACK/ERR; compares rdata exactly on reads and zero
on errors, but does not interpret successful write data. New per-edge state
checks cover all9 shadow words, scratch/errors/sequence/dirty/done/run/valid/start,
all3 active64-bit pairs/length/repeat, independently modeled side effects/COMMIT.
Existing sample/marker comparisons remain exact, no alignment correction.

Added verification/cpu/write_response_test.py and run_write_response.py. Focused
290ns regression PASS exit0 separately on Verilator and Icarus. Nine requests:
old-value write reproduction, full and partial-byte writes, exact reads, COMMIT,
sequence read, illegal RO write and unchanged ID read. Checks request capture,
execution/completion uniqueness and every-edge modeled state. Mutation checks
reject altered address/WE/data/SEL, wrong ACK/ERR and wrong read data. Both raw
nine-transaction JSON records byte-identical. Both compiler logs warning-free.
No baseline file or runner/policy was changed.

Reran exactly .venv/bin/python scripts/run_vexriscv_signoff.py --stage simulation
--sim verilator --hp 0 --kind 0: previous33885ns mismatch resolved; progressed to
44680ns, then FAIL exit1 at system_test.py mailbox pause assertion (line133 at
execution): mailbox0x40 while expected.valid=True. CSR-state and all actual I/Q/
valid/start/end comparisons immediately preceding that assertion passed through
this edge. Hard STOP honored; no later profile/simulator/reset/formal/synthesis/
LIFCL/final baseline tests run. Read-only inspection: firmware/control.c92 writes
RUN_ENABLE before line93 writes mailbox0x50. Progress mailbox is therefore not an
atomic run-state indication; ordering is a plausible explanation of this separate
observer assertion. It was NOT changed/bypassed; no further CPU rerun performed.
New failure XML/log/build log preserved under new_pause_failure/.

Updated docs/vexriscv_integration.md with established contract, original exact
transaction, checks and measured stop. Updated this private memory. All170
protected hashes unchanged; canonical CPU SHA256 remains
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
Frozen production/control RTL, ABI1.0, Python models and baseline policy unchanged.
No hardware/sudo/openFPGALoader/staging/commit/push/tag. git diff --check PASS.
Previous complete baseline PASS remains historical; not claimed rerun this turn.

Tone firmware remains COMMIT->RUN_ENABLE and chirp COMMIT->RUN_ENABLE->START.
Tone START rejection checks were traversed before the new pause failure, including
modeled BAD_COMMAND, active preservation and no start event, but complete CPU
acceptance and all-profile negative-case signoff remain incomplete. No full
10000-sample CPU PASS or M6.2 completion claimed. M6.2 was allowed to continue
past the contract-correct local fix, and is now STOPPED at the new failure boundary.
Next: review the pause observer against actual RUN_CONTROL execution and waveform
latency; preserve existing waveform semantics and resume only after this STOP is
resolved. Result/evidence JSON in write_response_resolution/result.json.

## 2026-10-12 — Mailbox telemetry contract resolved; Icarus focused gate STOP

Read AGENTS.md and all2672 prior memory lines completely in bounded chunks before
inspection. Preserved existing untracked work and prior failure evidence. No RTL,
firmware, numerical model, frozen docs/control_plane.md or baseline policy edits.

Mailbox classificationB: firmware progress/debug telemetry. Existing integration
memory map calls0x40010000 progress/PASS/FAIL, full-wordRW. CPU memory resets/stores
mailbox_o and reads it back; no waveform-control fanout. Firmware/control.c92
writes RUN_ENABLE then93 stores mailbox0x50. The prior assertion inferred a timing
contract absent from firmware/docs/RTL. Frozen ABI anchors RUN_ENABLE to CSR B
execution, engine first sees it atC. Pause holds phase/IQ/pendingHP state and
clears valid/markers on disabled edges; resume obeys existing pipeline.

Before correcting the assertion, captured a separate diagnostic-only real-CPU
run through45100ns, no RTL/firmware change. Original main assertion stayed intact
while recording. Trace source/runner/JSON/logs under ignored
reports/vexriscv_integration/pause_resolution/. Zero-based cycle/edge time:
4464/44645ns DBus valid&ready store0x40000024=1,maskF; fetchPC0x80000760.
4465/44655ns Wishbone A captures; CYC/STB/WE1,ACK0/ERR0.
4466/44665ns CSR B executes, RUN0->1, ACK rises,valid0; fetchPC0x80000764.
4467/44675ns C consumes ACK, first resumed valid; observed44680ns,mailbox still40.
4470/44705ns local mailbox store0x40010000=0x50 accepted,visible44710ns;
fetchPC0x80000768. FetchPC is not a retirement/store-PC claim. Markers remain0.
Samples307 before resume,308 first resumed,311 mailbox update. Phase holds
0xb333327b then resumes to0xcccccc14 (increment0x19999999), mailbox edge0x199998df.
Trace includes pre/post PC, MMIO data/address/handshakes, RUN state, WB signals,
valid/markers, sample count/phase. Diagnostic completion is NOT acceptance PASS.

Modified verification/cpu/system_test.py: extracted shared execute_firmware,
replaced mailbox-valid assertion with pre-edge hardware-contract checking,
retained mailbox progress sequence and all exact bus/CSR/IQ/marker comparisons.
Added pause_observer.py: independent-model phase checks each edge, disabled-edge
state-hold and valid/marker checks, HP pending data/flags and chirp scheduler
state preservation paths. Real RUN writes recorded; required1,0,1 for focus and
1,0,1,0 for full run, paused interval>23,32 resumed samples. No offset/delay fix.
Added pause_resume_test.py for bounded realCPU prefix through32 resumed samples,
using unchanged ROM/firmware and same cycle checks as main. Modified new CPU runner
only to select --stage pause with separate build/result artifacts; not the existing
baseline runner. Updated docs/vexriscv_integration.md with contract/trace/results.

Actually ran .venv/bin/python scripts/run_vexriscv_signoff.py --stage pause
--sim verilator --hp 0 --kind 0: PASS exit0;4499cycles/44990ns,529 paused engine
edges,firstresume cycle4467,32 resumed samples. CPU RUN executions3630=1,3937=0,
4466=1; exact waveform/control/phase/state checks PASS through focused endpoint.
Verilator build no warnings beyond already scoped/waived generated diagnostics
(no residual warnings). The former44680ns boundary is passed in this focused run.

Equivalent focused Icarus command: FAIL exit1 at31725ns converting d_data toint
in CPU request observation (system_test.py line58). LogicArray contains non-0/1
bits. Verilator atsame cycle3172 logs an ABI_VERSION READ at0x40000004, with its
unused data payload0xc5ceeb25; this cross-reference is not proof of identical
Icarus transaction semantics. No X coercion/filtering or observer fix applied.
Icarus build also emits new timescale-inheritance diagnostics on3 new CPU modules
and missing explicit unit/precision on12 existing design elements. Existing runner
automatically executed simulation before these compile diagnostics were inspected.
STOP upon inspection; no waivers, timescale workaround or further run attempted.
No cross-simulator agreement claim; focused Icarus did not reach pause/resume.

Main full CPU rerun NOT RUN after focused Icarus gate failure. Furthest acceptance
checked point44990ns (focused Verilator); diagnostic-only endpoint45100ns; prior
main remains44680ns historical failure. Later waveform profiles,CPU cross/reset,
adapter formal,synthesis,LIFCL preflight and final baseline NOT RUN this turn.
Existing baseline PASS is historical, not rerun. Tone/chirp firmware sequences
remain COMMIT->RUN_ENABLE and COMMIT->RUN_ENABLE->START respectively; full tone
START negative-case/milestone signoff remains incomplete despite prior traversals.

All170 protected hashes unchanged, canonical CPU remains
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
No hardware,sudo,openFPGALoader,staging,commit,push,tag. Untracked files retained.
Logs/XML/trace/focused result and STOP summary preserved in pause_resolution/.
M6.2 was allowed past the testbench-local mailbox correction but is now STOPPED
at Icarus warning/unresolved-value boundary. Next: separately establish Icarus
time context and read-command payload validity before any correction; do not
weaken meaningful read-data/write-payload checks or change verified behavior.

## 2026-10-13 — Icarus read-command X diagnosed; new RAM-write boundary STOP

Read AGENTS.md and all2748 prior memory lines completely in bounded chunks.
Preserved all untracked work. Reproduced exact focused Icarus pause test,compact
tone,seed6201,unchanged firmware/CPU/RTL:FAIL31725ns/cycle3172. Raw capture shows
openrf_vexriscv_system.d_data32bits XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX,valid1 ready1
wr0,address40000004,maskF,response-ready0,error0,rdata0,reset0. ExecutePC80000200,
instruction00462503 (lw a0,4(a2)),fetchPC8000020c. WBidle,CYC/STB/WE/ACK/ERR0,
addr0,SEL F,wdata0,rdata4f524649 andCSRreadback4f524649(previousIP_ID).
Canonical uninitialized x4 register flows via sync readport1/decode_RS2/execute_RS2
to unconditional store-data mux. LOAD immediate4 selects unused rs2index4.
Pinned provenance/canonical/nativeDBus source establish store-data has no meaning
forREAD; load data is separate dBus_rsp_data gated by response-ready/load state.
Original issue is observer,not a valid-read response X or proved CPU fault.

Corrected newobserver only: requestdataNone forREAD withoutconversion,WBpayload
observed onlywhenactive,successfulwriteresponsedataNone. Exactwritepayload/SEL/
address/ACKERR/read/errorresponse andevery-edgeCSRstate/COMMIT/run/samplechecks
retained. NewDBusObserver enforces resolvedrequiredreadresponses,ownership and
MMIOexpecteddata aftercheckedWBcompletion; noXcoercion. Addedfocusedx_state_test
prefix throughABI/SCRATCH, newrunnerstagex-state. TesthasNOTpassed.

Icarus12 installedmanual documents+timescale commandfile default,compilationunits,
-g2012 andmissing/inheritedwarnings. Cocotbalreadysupplies+timescale+1ns/1ps.
Default/sourceorderalone retains15missingwarnings; SVcompilationunitdeclarations
remove missingwarning butleave3inheritancewarnings ifCPUprecedesownmodules.
Addedverification/cpu/simulation_time.sv(timeunit1ns;timeprecision1ps),compiled
first,canonicalCPUlast. Probeandnewfocusedbuildexit0,zero warnings. Bothold/new
vvp scopesall.timescale-9 -12: effective timing unchanged. NoRTLdirective,delay,
clockchange orwarningsuppression. Runner nowhardfailsIcarusbuildwarnings before
simulation. CanonicalCPUimmutable. NoVerilatorwarning-policychanges.

NewXregressionFAIL28805ns/cycle2880: accepted fullwordRAMWRITE800103f8,maskF,
data32X,validreadywr1,rspready0/error0/rdata0,allWBsignals0,reset0. ExecutePC
800001b4,instruction00812423=sw s0,8(sp),fetchPC800001c0. Compiler mainprologue
savesuninitializedcallee-savedx8/s0. Startupdoesnotinitializeit;CPUzeroBootfalse.
Capturedsamefailureondiagnosticrerunwithoutchangingassertion. Thisisactualwrite,
notunusedreadpayload; stopped withoutexcludingit orinitializingfirmware. Whether
savedunknownstateislaterrequired remainsunverified; noRTLbug/validreadXclaimed.

IcarusXregressionFAIL;VerilatorequivalentNOTRUNafterstop. Pause/mainNOTRERUN;
priorVerilatorfocusPASS44990ns historical. Currentoriginalreproduction31725ns;
strengthenedregressionstops28805ns. ABI/SCRATCHcompletionnotverifiedbynewtest.
Laterprofiles,crosssim,reset,formal,synthesis,LIFCL,finalbaselineNOTRUN.

Modifiednewverification/cpu/system_test.py,scripts/run_vexriscv_signoff.py,
docs/vexriscv_integration.md. Createddbus_observer.py,x_state_test.py,
simulation_time.sv;privatereport/logs/probes/rawcapture/preservationauditunder
reports/vexriscv_integration/icarus_resolution/. All170protectedhashesunchanged;
CPUhash0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c.
CPUintegrationRTLmatchesoriginalexceptpriormailboxrename;firmwareunchanged.
Tracked/indexunchanged,nohardware/sudo/openFPGALoader/gitadd/commit/push/tag.
ABI1.0unchanged;toneCOMMIT->RUN_ENABLE,chirpaddsSTART;no newtoneSTARTsignoff.
M6.2STOPPED.Nextreviewactualuninitializedcallee-saveRAMwrite/requiredresponse
contractbeforeresumption;do notautomaticallyweakenobserverorchangefirmware.

## 2026-10-13 — Deterministic firmware entry PASS; compact-chirp final assertion STOP

Read AGENTS.md and complete2804-line memory (prior full bounded read retained,
latest appended entry read in full); inspected untracked state before edits.
User authorizes deterministicsoftwarestartup,retainsstrictacceptedwrite/readX
checks,andrequiresSTOPonnewfunctional/acceptancefailure. No RTL change.

Auditedstart.S,selftest.S,control.c,link.ld,exactoldlinkeddisassemblyandpsABI.
PC800001b4sw s0,8(sp) ismainprologue(main800001ac),savescallee-savedx8 into
800103f8; s1similarlysaved800103f4. Compilerlateruses s0/s1 forCSR/mailboxbases
acrossdelaycalls. No mainreturn/epilogue/reload fromtheseslots exists; allpaths
endinloops. s0/s1assignedconstantsbeforeaddressuse,so oldsavedunknownbitsdo not
feedlaterMMIO/config/control/PASSFAIL inthisbinary,though acceptedstorepayload
remainsmeaningful. CategoryC ABI-legalunspecifiedincomingstate,notCPUresetbug,
illegalinstructionorcompilererror. CPUzeroBootfalse preserved.
Originalentry:ra/spinitializedbycall/stacksetup;t0–t2startupaddresses;t3onlyif
nonemptydatacopy(actual.dataempty),thenassignedbyselftest;gp/tp,t4–t6,s2–s11,a7
unusedunspecified;s0/s1savedbeforeinit;a0selftestresultbeforeCuse;a1–a6compiler
assignbeforemeaningfuluse. Fullregistertable/sourceattributioninnewauditreport.

Changedonlyfirmware/start.S amongfirmware: afterRAMclear/datacopy add29RV32IADDI
zeroingx3–x31,thenfinalspandcallra. Noaddedx0write,nostackclobber,noCRT/traps/OS.
gp/tpzero unusedcontexts(noTLS/small-data/gprelaxation). RobustallGPRentrypolicy,
notjusts0specialcase;116bytesadded. selftest/control/link/headerunchanged.
Addedverification/cpu/startup_observer.py;integratedintonewsystem_test.py.
Read-onlyrealCPUcommitobservationbeforefirstmaininstructionretireschecksall31
GPRs:x3–31zero,sp80010400,ra800000cc. ExistingDBusXchecksunchanged,nocoercion.

Actuallyran --stage firmware:twoELFbuildsidentical,Clang/LLVM21.1.8,LLD22.1.8,
-march=rv32i -mabi=ilp32;601instructionauditPASS,noM/C/CSR/FP/unsupportedopcode.
Payload2404bytes,ROM4096bytes,RAM1024bytes;readelfconfirmsentry80000000,ELF32,
littleendian,RISC-V,flags0. NewSHA256:
ELF d3e2460a86add95f62a3984ceb704a6661ff439cfc86171eaff85ec8e43d782c
binary 94a9a05336641f29ca784a463ebedae7b3b89cd1ea868312e6947ce90b1fca0e
paddedROM fec7274fb0ee3f7ca121e27151558d2a62c734765a7d2f1ded3d428c7513ba29
hextext 5611f0526d79c3d0c74ae6e0257d231e7c0fcfd5132b4c02ffcf2d48700cec19
Oldimage/disassembly/manifest/startupfullypreservedstartup_resolution/firmware-before.

Executed --stage x-state --sim icarus/verilator --hp0 --kind0(seed6201):bothPASS
32980ns/3298cycles,completeJSONidentical(292DBusevents,23CSR/WB/progressevents).
Centrycycle2904,mainnew80000220;s0saveatnewPC80000228cycle2909/29095nswrites0
maskFto800103f8. ABIcompletedreadcycle3205/32055ns00010000,error0;
SCRATCHcycle3264/32645ns81234567,error0. NoarchitecturalX,newwarningorcoercion.
StartupinstructionoverheadshiftsabsolutePC/timing,notwaveformalignmentcorrection.

Thenfocused --stage pause bothsimulatorsPASS45280ns/4528cycles;entireresults
includingper-edgewaveform/phaseandbustranscriptsexactlyequal.529pausededges,
32resumedsamples;RUNCSR3659=1,3966=0,4495=1;firstresume4496(nextedge).
Maincompacttone --stage simulation bothsimulatorsPASS382770ns/38277cycles,
entireresultJSONexactlyequal.63CSRtransactions,33952validsamplesexactagainst
Python(first10000acceptancerecordssaved),allI/Q/valid/start/endmismatch0,
noalignmentcorrection;CPUselftest/ABI/SCRATCH/atomicCOMMIT/status/negativechecks.
ToneSTARTrejectiontwice verifiedBAD_COMMAND/activeunchanged/nostart.
ToneusesCOMMIT->RUN_ENABLE;chirpfirmwareCOMMIT->RUN_ENABLE->STARTunchanged.

AuthorizedcontinuationcompactchirpVerilatorFAIL143740nsatfinalsystem_test.py
assert len(samples)==10000 and m.done and not transaction. Samplecount10000exact,
m.doneFalse. Allprecedingper-edgeI/Q/valid/markers/phase/CSR/buschecksPASS and
firmwarePASSmailboxreached;fullchirpacceptanceFAIL. Read-onlyinspectionfirmware
checksDONEthenCLEAR_STATUSbeforefinalPASS,whichclearsmodel/frozenstickyDONE.
Likelyfinalobserverexpectationissue; NOTchangedorrerun. UserhardSTOP honored.
NoIcaruschirp/HPprofiles/randomresetcampaign/adapterformal/genericsynthesis/
LIFCLpreflight/finalbaselineexecutedafterstop. PriorbaselinePASS historical.
Furthestacceptedpoint382770ns(compacttone),newchirpfailure143740ns.

Updateddocs/vexriscv_integration.mdandthismemory. Evidence/result/audit/crossJSON/
firmwarehashes/failurelogs/XMLunderreports/vexriscv_integration/startup_resolution/.
All170protectedhashesunchanged;canonicalCPU
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463cunchanged.
ProductionRTL/control/ABI1.0/physicalevidence/baselinepolicyunchanged;newCPU
integrationRTLalso untouched. Tracked/indexclean,diff--checkPASS,alluntracked
workpreserved. Nohardware/sudo/openFPGALoader/gitadd/commit/push/tag.
M6.2allowedpaststartupgates,nowSTOPPEDatnewcompactchirpfinalDONEexpectation.
Next: establishDONEassertionreferencepointagainstCLEAR_STATUScontractbeforefix;
do notmodifyverifiedRTL/ABIorautomaticallyrepairsubsequentfailure.

## 2026-10-13 — Milestone 6.2 completion lifecycle and full verification

Resumed at the compact-chirp final-state assertion. Read `AGENTS.md` and
`PROJECT_MEMORY.md` before work. No production RTL, CSR ABI, canonical VexRiscv,
or physical evidence changed. No hardware, sudo, openFPGALoader, or Git
publication command was used.

Established the prior `m.done` failure as a testbench final-state assumption
error. In the frozen design, the chirp engine emits a one-cycle completion event
with the final valid/end-marked sample. `STATUS.DONE` is sticky and sets on the
following edge; BUSY drops with that status update. Firmware polls BUSY to zero,
then reads and verifies DONE=1 before issuing CLEAR_STATUS. CLEAR_STATUS clears
DONE and error bits; firmware writes its PASS mailbox afterward. The independent
Python model's `m.done` models sticky software-visible DONE, so it is expected to
be zero after clear. Production behavior and ABI 1.0 were not changed.

Focused compact-chirp trace (zero-based cycles): START 3664; final sample/end
marker/engine completion event 14193; BUSY low and sticky DONE set 14194; BUSY=0
poll observed 14198; DONE=1 read observed 14216; CLEAR_STATUS accepted/executed
and DONE cleared 14250; PASS mailbox 14373. Added
`verification/cpu/completion_observer.py` and `completion_test.py`; focused
completion lifecycle passes in Verilator and Icarus with identical cycle records.
The main system observer now requires proof that completion was reached, firmware
observed it, and CLEAR_STATUS cleared it before PASS. It does not require sticky
DONE to survive the intentional clear.

Compact chirp now passes Verilator and Icarus, exactly 10,000 comparison samples
each. High-purity tone/chirp also pass both simulators, exactly 10,000 samples
each. Four-profile cross-simulator records are identical. All four have zero I/Q,
valid, start-marker and end-marker mismatches and no alignment correction. Tone
uses COMMIT -> RUN_ENABLE; chirp uses COMMIT -> RUN_ENABLE -> START. Tone START
negative checks still return BAD_COMMAND and preserve active configuration.
Paused-edge preservation/resume passed both simulators (529 paused edges and 32
exact resumed samples). Randomized reset abort/restart checks passed for all four
profiles in both simulators at seed 6201; compact tone also passed both at seed
6202. Existing deterministic startup/X-state checks pass in Icarus and Verilator.

Added `verification/formal/openrf_dbus_wishbone_formal.sv` and the
`adapter-formal` stage in `scripts/run_vexriscv_signoff.py`. Yosys 0.52 temporal
induction passes eight adapter assertions (induction depth 5); six separate SAT
cover goals for command, response, ACK, write, read and ERR are reachable. The
formal environment assumes the frozen slave protocol: ACK/ERR are mutually
exclusive and only asserted while adapter CYC/STB are active. Adapter read
response data is exact; successful write response data is not compared.

Strict integration `--Wall` lint passes for all four profiles. No repository-owned
RTL warning waivers were used; existing narrow source/class waivers apply only to
canonical generated VexRiscv. Added `scripts/synth_vexriscv_integration.py`; generic
Yosys synthesis plus `check -assert` passes all four profiles with 32,369 compact
tone, 33,337 compact chirp, 49,510 high-purity tone and 50,897 high-purity chirp
generic cells. Added `verification/lifcl40/vexriscv_preflight_top.sv`, its
synthetic-pin PDC, and `scripts/run_vexriscv_lifcl40_preflight.py`. Both compact
and high-purity chirp preflights route on LIFCL-40-9BG400C at the documented
native 12 MHz. Reported Fmax is 91.7768 MHz compact and 94.4109 MHz high-purity;
utilization respectively 6728/6836 OXIDE_COMB, 1496/1700 OXIDE_FF, and 1/8 EBR.
These are offline synthetic-pin feasibility results, not hardware evidence.

Ran final `.venv/bin/python scripts/run_verification_signoff.py`: PASS, including
tools/policy, frozen hashes, all 247 baseline tests, strict baseline lint,
randomized reset, Verilator/Icarus cross-simulation, formal (133 assertion
instances, 49/49 covers), and final hash recheck. Independently compared all 170
entries in `reports/git_hygiene/milestone6_2a/protected_hashes.json`; zero changed.
Pinned VexRiscv SHA256 remains
`0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c`. Firmware
startup/build remain unchanged from the deterministic RV32I audit. Updated
`docs/vexriscv_integration.md` with the contract, event timeline and final
evidence. Milestone 6.2 simulation/verification acceptance is complete; physical
CPU execution remains out of scope for this milestone.
The CPU runner's `--stage all` evidence audit also passes and validates the saved
four-profile simulations, reset seeds, focused regressions, adapter formal
covers, lint, synthesis, native-clock device preflight and final baseline report.

## 2026-10-13 — Milestone 6.2 final code review / publication readiness

Read `AGENTS.md`, this complete project memory, `docs/vexriscv_integration.md`,
the frozen ABI and verification policy, and the pinned VexRiscv provenance before
review. Starting Git state: repository root `/home/OWNER/projects/open-rf-ip`,
branch `master`, HEAD `d406f82da12f27f348a40dedba3118f7c828bd73`, equal to
`origin/master` (0 ahead/0 behind). No staged changes, tracked modifications or
deletions. Exactly 30 untracked public M6.2 candidate files were present; all are
the expected CPU RTL, firmware, scripts, verification/formal, LIFCL preflight and
integration documentation. No unrelated files were found.

The expected 6.2A baseline exists and is HEAD/ancestor. Canonical
`third_party/vexriscv/VexRiscv.v` remains SHA256
`0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c`, 134457 bytes
and 2520 lines. `scripts/regenerate_vexriscv.py --check` passed byte/hash checks;
provenance, MIT license hash and raw-byte attributes are consistent. All 170
protected-file hashes independently rechecked with zero differences. Existing
production RTL, ABI 1.0 and physical evidence remain unchanged.

Executed the complete 6.1A signoff twice during this review:
`.venv/bin/python scripts/run_verification_signoff.py`, both exit 0. Each run
passed policy/tool and frozen-hash audits, 247 baseline tests, strict lint,
randomized reset, Verilator/Icarus cross-simulation, 133 formal assertion
instances, 49/49 covers and final frozen-hash recheck.

Executed M6.2 stages individually before `.venv/bin/python
scripts/run_vexriscv_signoff.py --stage all` (exit 0). The `all` stage is an
evidence-integrity audit, not a stage executor; individual firmware, lint,
simulation, reset, formal, synthesis and preflight commands were rerun.
Firmware built reproducibly with Clang/LLVM 21.1.8 and LLD 22.1.8, target
`riscv32-unknown-elf`, `-march=rv32i -mabi=ilp32`; 601 decoded instructions,
2404-byte payload / 4096-byte ROM, 1024-byte RAM, entry `0x80000000`. ELF SHA256
`d3e2460a86add95f62a3984ceb704a6661ff439cfc86171eaff85ec8e43d782c`, binary
`94a9a05336641f29ca784a463ebedae7b3b89cd1ea868312e6947ce90b1fca0e`, padded ROM
`fec7274fb0ee3f7ca121e27151558d2a62c734765a7d2f1ded3d428c7513ba29`.

All four real-CPU waveform builds passed in Verilator and Icarus, with exact
10,000-sample Python comparisons, zero I/Q/valid/start/end mismatches, no
alignment correction, and identical result/transcript JSON. Fresh test cycle
counts: compact tone 38277, compact chirp 14374, high-purity tone 38233,
high-purity chirp 14330. Focused X-state, pause/resume and completion/CLEAR_STATUS
tests passed both simulators with identical JSON. Pause checked 529 disabled
edges and 32 resumed samples. All four reset profiles passed both simulators at
seed 6201; compact tone additionally passed both at seed 6202. The nine-transaction
write-response regression passed both simulators.

CPU adapter formal passed 8 assertions by Yosys temporal induction (depth 5) and
reached all 6 cover goals. Strict four-profile Verilator `--Wall` lint passed with
zero residual warnings; the 79 narrowly scoped warning-class/line waivers per
profile apply only to the immutable canonical CPU. No owned-RTL waivers or global
warning downgrade were used. Generic Yosys synthesis passed all profiles with
32369/33337/49510/50897 cells. The only observed Yosys warning was the existing
CSR shadow array lowered to registers for byte-write behavior; it was not
suppressed and is now documented in `docs/vexriscv_integration.md`. LIFCL-40-9BG400C
offline synthetic-pin preflight passed routing/timing against 12 MHz: compact
91.7768 MHz, 6728 COMB/1496 FF/1 EBR; high-purity 94.4109 MHz,
6836 COMB/1700 FF/8 EBR. No hardware operation was performed.

The public integration doc now explicitly identifies retained intermediate
STOP/FAIL reports as superseded and clarifies that the frozen CPU-independent
control-plane/provenance documents describe their earlier scope. This avoids
misreading old no-CPU statements as current M6.2 status; those frozen files were
not changed. Final untracked scope remains the same 30 candidate files; Python
AST, whitespace, internal documentation links, sensitive-string/machine-path
scan, protected hashes and `git diff --check` pass. `AGENTS.md`, this memory,
reports, build outputs and `.venv` remain ignored/private. Nothing was staged,
committed, pushed, tagged, released, opened as a PR, or programmed to hardware.

Next step: present the exact 30-file scope and proposed commit for project-owner
review. Wait for explicit owner approval before staging or publication. Do not
start Milestone 6.3 before M6.2 scope is approved and closed.


## 2026-10-13 — Milestone 6.2 final owner-review audit rerun

Read `AGENTS.md` (181 lines), the full `PROJECT_MEMORY.md` (3024 lines before
this entry), `docs/vexriscv_integration.md`, the frozen control-plane ABI, the
verification policy, VexRiscv provenance, all candidate RTL/firmware/formal/
preflight sources, and current Git state. Repository root is
`/home/OWNER/projects/open-rf-ip`. No source or candidate file was
modified. This memory append is private/ignored as established policy requires.

Git: `master` at `d406f82da12f27f348a40dedba3118f7c828bd73`, upstream
`origin/master`, 0 ahead/0 behind. Expected M6.2A baseline is an ancestor. No
tracked modifications/deletions, no staged changes, and exactly 30 untracked
candidate files in the documented CPU demonstration scope. `git diff --check`
passes. No unrelated files found. AGENTS.md, PROJECT_MEMORY.md, internal reports,
build outputs, firmware images, simulator logs and caches remain ignored/private.

Baseline aggregate actually rerun:
`.venv/bin/python scripts/run_verification_signoff.py` — complete exit 0.
Tool/policy, protected hashes, 247-test baseline, strict lint, randomized reset,
Verilator/Icarus replay, formal, final hashes all PASS. Fresh `baseline.xml` and
`signoff_results.json` are under `reports/verification_hardening/`; result JSON
reports PASS/247 tests, 133 baseline assertion instances, 49/49 covers. One
redundant second invocation was accidentally started while the first long-running
session was still active and was explicitly interrupted during its baseline stage
(exit 130); it is not the authoritative result, ran no completed aggregate, and
caused no source changes. The original sequential invocation completed exit 0.

M6.2 stages actually rerun sequentially:
- `.venv/bin/python scripts/run_vexriscv_signoff.py --stage firmware`: exit 0;
  two reproducible Clang/LLVM 21.1.8 + LLD 22.1.8 RV32I/ILP32 builds, 601
  instructions audited, 2404-byte payload / 4096-byte ROM, 1024-byte RAM,
  entry 0x80000000. ELF SHA256
  d3e2460a86add95f62a3984ceb704a6661ff439cfc86171eaff85ec8e43d782c.
- `.venv/bin/python scripts/run_vexriscv_signoff.py --stage lint`: exit 0;
  four strict Verilator `--Wall` elaborations, no residual diagnostics.
- `.venv/bin/python scripts/run_vexriscv_signoff.py --stage adapter-formal`:
  exit 0; eight Yosys temporal-induction assertions pass at depth 5 and all six
  command/response/ACK/write/read/ERR cover goals are reachable.
- `.venv/bin/python scripts/synth_vexriscv_integration.py`: exit 0; generic
  Yosys synthesis and `check -assert` pass all four profiles, cells
  compact-tone 32369, compact-chirp 33337, HP-tone 49510, HP-chirp 50897.
- `.venv/bin/python scripts/run_vexriscv_lifcl40_preflight.py`: exit 0; both
  chirp synthetic-pin profiles route on LIFCL-40-9BG400C against 12 MHz.
  Compact 91.776802 MHz, 6728 COMB/1496 FF/1 EBR; HP 94.410873 MHz,
  6836 COMB/1700 FF/8 EBR. These remain offline feasibility evidence only.
- Eight `--stage simulation` runs passed: all compact/HP tone/chirp profiles
  in Verilator and Icarus. Each has 10000 exact consecutive independent-Python
  samples, all I/Q/valid/start/end mismatch counts zero, no alignment correction;
  each profile's complete result/transcript JSON is identical across simulators.
- Reset stress passed both simulators for all four profiles at seed 6201 and
  compact tone at seed 6202. Focused startup/X-state, pause/resume and completion/
  CLEAR_STATUS stages passed in both simulators. Pause verifies 529 disabled
  edges and 32 resumed samples. Nine-transaction write-response regression
  passed in both simulators.
- `.venv/bin/python scripts/run_vexriscv_signoff.py --stage all`: exit 0.
  This command is an evidence-integrity audit (not stage executor) and confirms
  fresh results, profile transcript equality, reset records, formal, lint,
  synthesis, preflight, baseline and protected hashes.

Independent checks: `scripts/regenerate_vexriscv.py --check
third_party/vexriscv/VexRiscv.v` PASS; VexRiscv SHA256
0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c and MIT
LICENSE SHA256 230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760.
All 170 entries in `reports/git_hygiene/milestone6_2a/protected_hashes.json`
match. Production RTL, ABI 1.0, physical evidence and frozen CPU are unchanged.
Candidate source audit finds 30 files, Python AST/whitespace/UTF-8/NUL/sensitive
pattern/machine-home-path/internal-Markdown-link checks PASS. No source warnings
are suppressed. The 79 narrowly file/class/line-scoped Verilator waivers apply
only to the hash-pinned generated CPU. Documented Yosys shadow-array memory
lowering warning is retained and not suppressed.

Reviewed adapter ownership/termination/error/read-data behavior, byte lanes,
address decode, reset abort, CSR/atomic COMMIT operation and ROM/RAM windows.
Firmware initializes writable GPRs before C use, audits final RV32I disassembly,
checks error/status, uses tone COMMIT->RUN_ENABLE with tone START rejected, and
chirp COMMIT->RUN_ENABLE->START; sticky DONE is read before intentional
CLEAR_STATUS. Existing historical STOP investigations remain in documentation
but are explicitly marked superseded by their resolution entries. No physical
CPU operation occurred; the nextpnr wrapper has synthetic pins and is not a board
interface.

No commit, push, tag, release, pull request, staging operation, hardware access,
or FPGA programming was performed. M6.2 review result: READY FOR OWNER REVIEW.
Next action: present exact 30-file public scope and proposed commit body; await
explicit approval before any Git publication and do not begin M6.3 first.


## Milestone 6.2 publication status (2026-10-14)

The project owner approved and published the reviewed Milestone 6.2 scope locally in Git. Commit: `3435cc74d802bbade1012ead802762a77a8a5f5c` (`Milestone 6.2: integrate verified VexRiscv control`). Exactly the 30 reviewed public files were committed; `AGENTS.md`, this private memory file, reports, logs, build outputs, generated binaries, caches, and unrelated KiCad files were excluded.

Before staging, confirmed `HEAD` was baseline `d406f82da12f27f348a40dedba3118f7c828bd73`, `master` matched `origin/master`, pinned `VexRiscv.v` SHA-256 was `0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c`, protected-file hash audit passed (170 files), both requested signoff commands exited 0, exact 30-file scope matched, and `git diff --check` passed.

Final signoff results: baseline aggregate reported 247 tests, 133 formal assertions and 49/49 covers passing, strict lint, randomized reset, cross-simulator agreement, and protected hashes passing. VexRiscv aggregate evidence audit passed; full CPU workflow reported all four compact/high-purity tone/chirp profiles with exact 10,000-sample independent-Python comparisons in Verilator and Icarus, reset/pause/completion tests, 9 write-response cases, adapter formal (8 assertions, 6 covers), generic synthesis `check -assert` for all four profiles, and offline LIFCL-40-9BG400C synthetic preflight at 12 MHz. Compact Fmax was 91.7768 MHz; high-purity Fmax was 94.4109 MHz. Firmware reproducibility and RV32I/ILP32 audit passed. No physical CPU-integrated board operation or analog/RF performance is claimed.

The post-commit worktree is clean. `master` is ahead of `origin/master` by one commit; nothing was pushed. No tag, release, pull request, or FPGA programming/hardware write operation was performed.


## Current milestone — 2026-10-17 — Milestone 6.3A CPU board bitstream prepared

Read AGENTS.md and all of PROJECT_MEMORY.md before changes; reread both fully
before completion. Starting revision was `3435cc74d802bbade1012ead802762a77a8a5f5c`
and the worktree was clean. No production waveform RTL, control ABI, CPU RTL,
third-party VexRiscv source, or KiCad files were changed. No hardware access,
FPGA programming, external-memory write, Git staging/commit/push/tag/release was
performed.

Verified board facts using Lattice CrossLink-NX Evaluation Board User Guide
FPGA-EB-02028-1.7 and established repository board constraints: nominal native
12 MHz U1 clock through JP2 to L13; JP2 installed / JP1 open; bank 1 fixed at
3.3 V; active-low D3/LED0 on E17 and D4/LED1 on F13. All three I/Os use
LVCMOS33. The CPU demo has no external reset input; a configuration-initialized
three-bit counter holds synchronous reset for four clock edges and releases it
synchronously. Physical reset behavior is not claimed. D3 indicates firmware
setup success. D4 latches on after nonzero I/Q or a chirp marker has been seen;
firmware/bus errors also light D4 and keep D3 off.

Added a board-only compact chirp top, evidence-based PDC, explicit source
manifest, reproducible build/audit scripts, and autonomous `firmware/board_demo.c`.
Firmware checks IP/ABI/capabilities; commits compact repeating 10,000-sample
chirp with start word 0x0aaaaaab and step 0x0000d1b7; enables and starts the
engine, then waits with repeat active. Added explicit `--board-demo` selection
to firmware builder; its default M6.2 verification-selftest build remains
unchanged and was checked against prior hashes. Added board-top cocotb test and
runner. Added a CPU-demo README with owner-only programming steps and prepared
report `reports/milestone6_3a_cpu_board_bitstream.md`.

Final `bash fpga/lifcl40/cpu_demo/build.sh` PASS. Flow checks register header,
rebuilds/audits firmware before synthesis, runs strict Verilator `--Wall` lint
(existing narrowly scoped canonical CPU waivers only), generic pre-map Yosys
`check -assert`, target `synth_nexus`, nextpnr route with the board PDC at 12 MHz,
Project Oxide pack/unpack/repack, byte compare, SHA256 and audit. Generic netlist
audit confirms CPU/control/chirp hierarchy and exact all-1024-word `$readmemh`
ROM initialization. Mapped netlist contains 1 compact waveform DP16K and CPU
resources. The only Yosys warning is existing documented CSR shadow-array
lowering to registers; no warning was suppressed.

Bitstream: `build/lifcl40/cpu_demo/cpu_demo.bit`, SHA256
`6fe18e8458803643aa62d95b067f4af9531457486de6a7c36a412dde3357941a`.
Board firmware is 143 RV32I instructions / 572 payload bytes; binary SHA256
`1d302c3c8c43f8717cdc9a3dcf27ce7fc2f5cb942cfda6626b8648e6f9e8e1a6`;
ROM hex SHA256
`a3ca76b2d511bb6437c54e393ed2ce2809cedfdf498f37b361a59662069dfc56`.
CPU ROM is exact 1024x32 contents. Pack/unpack/repack images are byte-identical.
Target timing: recognized 12 MHz clock, Fmax111.495155 MHz, slack+74.364334ns.
Resources: 4122 OXIDE_COMB,1503 OXIDE_FF,1 OXIDE_EBR,160 RAMW,1 DCC,
3 SEIO33_CORE,1 VCC_DRV. Routed pins verify L13/E17/F13 LVCMOS33.
Versions: Verilator5.032, Yosys0.52 fee39a3284, nextpnr-nexus0.11.1-31-g3edea68e,
prjoxide0.1, Clang21.1.8, LLD22.1.8.

Commands actually passed: `bash -n fpga/lifcl40/cpu_demo/build.sh`;
`bash fpga/lifcl40/cpu_demo/build.sh`;
`.venv/bin/python scripts/run_cpu_demo_sim.py` (one passing result, success
mailbox, no bus fault, >=20,000 valid samples and >=2 start/end markers, D3/D4
status);
`.venv/bin/python scripts/run_verification_signoff.py` (247 baseline tests,
lint, randomized reset, cross-simulation, formal and hashes PASS);
`.venv/bin/python scripts/run_vexriscv_signoff.py --stage simulation --sim
verilator --hp 0 --kind 1` PASS;
`.venv/bin/python scripts/run_vexriscv_signoff.py --stage firmware` PASS with
default M6.2 ELF/binary/ROM hashes unchanged; `--stage all` evidence audit PASS;
`git diff --check` PASS. A first lint found unused board outputs and was fixed
without waivers. A first board simulation exposed that the original firmware
builder only selected the self-test; explicit board-demo selection was added,
and the final board simulation passed. Final `build.sh` was rerun successfully.

This is offline static and simulation evidence only, not physical operation or
measured clock/performance. Owner manual SRAM load is documented in
`fpga/lifcl40/cpu_demo/README.md` and the M6.3A report. Physical CPU boot,
reset, LED behavior and waveform operation remain unverified. No host protocol
or external Wishbone master was added. Next step: owner-supervised manual
programming/observation; do not claim physical validation until the owner reports
the result. Nothing was committed or pushed.

## Current milestone — 2026-11-22 — Milestone 6.3B offline capture preparation PASS

Read AGENTS.md and all 3199 preexisting memory lines completely (bounded reads
recovered initial output truncation); inspected the working tree before changes.
HEAD remains 3435cc74d802bbade1012ead802762a77a8a5f5c. Existing uncommitted 6.3A
firmware/board/scripts/test work was preserved. User reports 6.3A was manually
programmed and board FT2232H serial OWNER_SERIAL detected; this supersedes the old
6.3A pending-programming statement as owner-reported provenance only. No new
physical waveform accuracy evidence was provided. CPU physical I/Q capture and
comparison remain NOT PERFORMED. Earlier standalone compact/HP physical passes
remain separate historical evidence.

Completed investigation and reported architecture, risks and changes before
modifying code. Added a separate board-only cpu_capture wrapper around the
unchanged openrf_vexriscv_system, compact chirp profile, with the identical
6.3A board_demo firmware. Actual CPU instructions configure the existing
memory/DBus/Wishbone/CSR path. No host bus master or waveform feedback added.
Reused capture_store.sv and capture_i2c.sv without edits: first valid chirp_start
triggers 1024 consecutive real engine samples; capture RAM freezes thereafter.
18-bit system I/Q is explicitly narrowed to 14 bits with a sticky sign-extension
check (no rounding/scaling). Capture starts before the success mailbox to retain
the first zero-phase chirp. Read-only CP63 metadata at byte0x1100 exposes version,
14-bit width, capture/bus/firmware/width flags and the actual mailbox. Successful
status flags0x21/mailbox0x600d600d required before/after double read.

RFC1 image/store/transport/old readers/decoders remain unchanged. New CPU reader
uses the existing pure decoder and established 0x2A, two-byte big-endian pointer,
repeated START, 64-byte chunks, two identical full reads at25kHz on FTDI channelB.
Additional status rejects old standalone capture designs. Hardware access requires
explicit --url ftdi://ftdi:2232h:OWNER_SERIAL/2 and local successful --build-audit;
--input is offline. New files refuse overwrite. CSV/raw/status/acquisition JSON
pin hashes and distinguish simulation/offline import/hardware readback. CP63 is
a design identity, not cryptographic proof of loaded bitstream; owner load record
is still required. No reader --url invocation was performed.

Independent comparison analysis/verify_cpu_capture.py uses unchanged ChirpModel
and numerical LUT, fixed start178956971 (0x0AAAAAAB), step53687 (0x0000D1B7),
length10000/repeatON, initialphase0, alignment0. Do NOT substitute historical
standalone capture step53692 (0xD1BC). Validates evidence hashes, CPU status,
RFC1 structure and exact raw/CSV identity before per-field exact comparison;
nonzero exit on rejected input/mismatch. Saves full comparison CSV/JSON.
Expected first tuple(index,I,Q,valid,start,end)=(0,8191,0,1,1,0), last
(1023,4425,6893,1,0,0); one start, allvalid1, allend0. Nominal12MHz configured
endpoint1999847.4530875683Hz; end at9999 is outside the capture.

Actual checks completed exit0:
- .venv/bin/python fpga/lifcl40/cpu_capture/build.py (final invocation).
  Strict Verilator --Wall with only existing canonical CPU waivers; generic
  pre-map Yosys and synth_nexus/check-assert; native12MHz board PDC route;
  Oxide pack/unpack/repack byte equality; source/ROM/RAM/pad/timing audit PASS.
- scripts/run_cpu_capture_sim.py: Verilator seed6302 and6303, Icarus seed6302,
  two cocotb cases each. RealCPU request ownership, exact WB responses/CSR model,
  20010 consecutive exact waveform samples; reset after137 captured samples;
  reset during I2C pointer transaction/reboot; wrongaddressNACK; boundary/range;
  frozenRAM and two complete4112-byte serial image reads. Header/status uses240
  clocks/halfbit (25kHz equivalent at12MHz); fullpayload20clocks/halfbit stress.
  Full result JSON/CSR transcripts/CSV/BIN/status bytes identical across all3runs.
  Icarus full simulation280.93s; no numerical or functional failure occurred.
- Same runner --board Verilator: actual board startup/pad top PASS,20010 exact
  samples, capture LEDs and five downstream reset edges. Clarifies prior6.3A
  wording: four counter increments plus registered release means FIVE reset
  edges seen by downstream sequential logic. Existing6.3A source untouched.
- .venv/bin/python -m pytest -q analysis/test_cpu_capture.py
  fpga/lifcl40/capture/test_format.py: final45PASS0.30s (initial43PASS before
  two CLI failure-return tests). Tampered/malformed/shifted/oldcapture/errorflags,
  inconsistent reads and raw/CSV mismatch rejected; exact single-code mismatches
  detected; output preservation; closed-form phase agreement; CLI exit1 checked.
- analysis/verify_cpu_capture.py against explicitly simulated files PASS1024,
  I/Q/valid/start/end mismatches0,rawCSVexact,offset0,max/RMSI/Q0.
  read_capture.py, read_capture_v2.py and new reader --input all executed offline;
  outputs equal the simulation CSV. These are NOT physical captures.
- scripts/run_verification_signoff.py completePASS:247baseline tests120.64s,
  strictlint,randomizedreset,Verilator/Icaruscross,133formalassertioninstances,
  49covers,initial/finalfrozenhashes. Evidence copied to reports/milestone6_3b.
- scripts/run_vexriscv_signoff.py --stage adapter-formal PASS:8assertions by
  temporal induction k5,6covers. No whole new CPU ISA-compliance claim.
- Cross-simulator/artifact/preservation audit and git diff --check PASS.
  All206preexisting tracked/untracked/source/evidence/image inventoried files
  byte-identical, including6.3A work,productionRTL/models/ABI/capture modules,
  canonicalCPU and old bitstreams. No production or firmware source edits.

Cycle evidence for integrated test with8resetedges (zero-based): STARTaccepted3040,
sample0at3041,firmwaresuccess3071,capturedone4065. Store writes sample0oneedge
afteroutput; writes1023anddone1024edgesafterfirstoutput. Capturing onlyafter
firmwaresuccess wouldmissfirstchirp. Newboard startup uses the existing6.3A
initialized reset pattern, separately verified as noted above.

Prepared image build/lifcl40/cpu_capture/cpu_capture.bit SHA256:
9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb.
LIFCL-40-9BG400C,recognized12MHz,Fmax108.201690674MHz,derivedsetupmargin
+74.091333566ns;4315OXIDE_COMB,1552OXIDE_FF,3EBR,160RAMW,1DCC,5SEIO33_CORE,
1VCC_DRV. ActualRAM mapping:twoPDPSC16K (capture32768bits),oneDP16K (waveformROM).
CPU ROM all1024x32words exactlymatch audited firmware hex. Firmware143RV32I
instructions/572payloadbytes,4096ROM/1024RAM,reproducible ELF unchangedfrom6.3A.
FirmwarebinarySHA2561d302c3c8c43f8717cdc9a3dcf27ce7fc2f5cb942cfda6626b8648e6f9e8e1a6;
ROMhexSHA256a3ca76b2d511bb6437c54e393ed2ce2809cedfdf498f37b361a59662069dfc56.
PinnedCPU0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c unchanged.
ActualpadsL13clock/F20SCL/E20SDA/E17D3/F13D4 LVCMOS33;open-drainSDAconstantzero
andcontrolledenableaudited. SameconfigI2C/I3C/slaveSPIrelease/persistence bits
survivepack. Boardguide1.7 rereadonline. Internal timing does not validate external
I2Celectricaltiming/nativeoscillatoraccuracy orphysicalCPUoperation.

Warnings retained: CSRshadowarray lowered to registers; Yosys generictristate
warning atSDA (mappedpad audited); ABCcombinationalnotice. No suppression added.
Initial newaudit incorrectly assumed3DP16K; corrected checker to1DP16K+2PDPSC16K
with exact capture instance names; noRTLchange. Initial failurelogs preserved.
Daemonrestart interruptedtoolvisibility; recovery saved intermediateartifacts
and restartedbuild whileolderinvocationwasstillfinishing. That olderrecovery
invocation detectedinterveningauditsourcechange andfailedsourcehashgate,notPASS.
Finalbuildsession completedexit0 withfinalsourcehashmatch andsuccessfulaudit.
See reports/milestone6_3b/recovery-note.txt; no hardware action occurred.

Created13publiccandidatefiles:fpga/lifcl40/cpu_capture/{cpu_capture_core.sv,
cpu_capture_top.sv,cpu_capture_sim.sv,sources.py,build.py,audit.py,
read_cpu_capture.py,README.md};analysis/{verify_cpu_capture,test_cpu_capture}.py;
scripts/run_cpu_capture_sim.py;verification/lifcl40/{cpu_capture_cocotb,
cpu_capture_board_cocotb}.py. Added private report
reports/milestone6_3b_cpu_capture_preparation.md; logs/results/hashinventories/
simulatedcaptures underreports/milestone6_3b; buildartifactsunderbuild/lifcl40/
cpu_capture. Updatedthismemory. Old6.3A files and allproduction files unchanged.

Ownerprocedure in fpga/lifcl40/cpu_capture/README.md documents exactnewimagehash,
JP2shorted/JP1open,manualSRAMloadonly,thenD3ON/D4OFF,explicitchannelBreader to
freshcpu_6_3b_run01.csv plusBIN/status/acquisition,offlineexactcomparison and
failurehandling. Readback configuresFTDI andwritesI2Cpointer,so counts ashardware
operation and was NOTexecuted byagent. No USB/FTDI/JTAG/I2Caccess,programming,
flashwrites,driver/permission/packagechanges,staging,commit,push,tag orrelease.
PyFtdi0.57.2/PyUSB1.3.1alreadyinstalled(metadatainspectiononly).

M6.3B OFFLINE PREPARATION: PASS. PHYSICAL CPU I/Q VALIDATION: NOT PERFORMED.
Next: owner manuallyloadsnewCPUcaptureimage, recordsload/LED/jumperprovenance,
readsphysicalsamples, thenofflinecomparator evaluates preservedphysicalevidence.
No fullphysicalchirp/end/repeat,analog/RF,SFDR or400MHzbandwidth claim.

## 2026-11-22 — Milestone 6.3B physical measurement visualizations

Owner reports successful physical acquisition and verification of 1024 CPU-driven
I/Q samples. This supersedes the previous pending-physical-capture status for
this prefix/configuration; formal milestone closure remains the owner's decision.
Read project instructions and memory, retaining the earlier complete bounded
reads in this session, and inspected current worktree. No hardware access,
production RTL/firmware/model modification, rebuild, programming, commit or push.

Created analysis/plot_cpu_capture.py and reports/milestone6_3b/visualizations/
README.md, visualization_audit.json and four requested PNGs:
fig01_fpga_vs_python_iq.png, fig02_fmcw_chirp.png,
fig03_numerical_error.png, fig04_linkedin_fpga_verification.png.
All 2400x1350, Matplotlib/NumPy, with Pillow integrity checks. Ran plotter twice
successfully; visually inspected all four final images after correcting initial
frequency-panel title clipping and presentation-panel margin/legend placement.
Physical data exclusively from reports/hardware_capture/cpu_6_3b_run01.csv and
its existing raw/status/acquisition sidecars. CSV SHA256
3e523d7469e49028f37af89eb10320840145acb54cc960e17b7e61a473ff03ea;
BIN bc8d8cd001d69d7036428936994def0962585547283667eed778e9a4a1fbbd9d.
Acquisition evidence_kind hardware_readback, correct FTDI channel/serial,
double_read true, successful CP63 status and embedded build audit checked.
Original capture and reports/cpu_6_3b_run01_comparison files unchanged by hashes.

Established compare() rerun offline; saved JSON and full comparison CSV agree.
Independent expected_rows()/ChirpModel/LUT regenerated all expectations using
start178956971, step53687, length10000, repeatON, phase0, nominal12MHz.
1024 exact matches: I/Q/valid/start/end mismatch counts0, max/RMSI/Qerror0,
alignment0. Signed int64 subtraction for errors; plotted arrays explicitly
checked against CSV and independently generated reference arrays.
No simulated measurement substitution, interpolation, normalization or shifts.
Figure2 distinguishes full programmed/calculated tuning ramp from 1023 unsmoothed
physical adjacent-phase frequency estimates at interval starts. Quantization
ripple is labeled; time/frequency use nominal clock, not measured oscillator.
Figure4 shows contiguous physical samples0–95 with metrics for all1024.
Only first1024 of10000 physically captured; no full chirp or analogRF claim.

Actual commands: .venv/bin/python analysis/plot_cpu_capture.py PASS twice;
.venv/bin/python -m pytest -q analysis/test_cpu_capture.py
fpga/lifcl40/capture/test_format.py:45PASS0.26s. No synthesis/lint/FPGA tests
rerun because this is visualization only. README documents regeneration,
provenance/validation and limits. Next: owner reviews graphics and decides formal
milestone closure. Existing source/evidence preserved; original physical report
not rewritten. No new FPGA development milestone started.


## 2026-11-22 — Milestone 6.3B finalization and authorized publication

Read AGENTS.md and all3378 prior memory lines completely in bounded reads;
inspected Git and all selected new/modified sources and relevant ignored reports.
Starting master3435cc74d802bbade1012ead802762a77a8a5f5c, upstreamorigin/master;
fresh gitfetch succeeded,0ahead/0behind. User now explicitly authorizes the
milestone commit and push, superseding prior no-commit/no-push restrictions.

MILESTONE6.3B PHYSICAL PREFIX VERIFICATION:PASS/COMPLETE. Owner reports manually
programming CPUcapture bitstream9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb,
D3ON/D4OFF and successful FT2232HchannelB readback of1024physical samples.
Offline comparisonPASS:all I/Q/valid/start/end mismatchcounts0,records0,offset0,
max/RMSI/Q0,rawCSVexact,CP63mailbox0x600d600d. Ownerobservations documented
separately; comparator owner-provenance-required field and acquisition/build
historical NOT_PERFORMED fields preserved. No independent programming/LED
attestation or programmer transcript claimed; no new jumper observation invented.

Publication scope51files:prepared6.3A firmware/board/build/simulation support,
6.3Bcapture wrapper/build/reader/tests/comparator,plotting script,final milestone
report,captureREADME,visualizationREADME,four2400x1350PNGs,originalsix physical/
comparison files,compact build/signoff/formal/cross/simulator result/run records,
new reports/.gitattributes and SHA256SUMS plus evidence/provenanceREADME.
Production RTL,existing CPU firmware,canonicalCPU,models,capture_store/transport,
originalevidence and all206pre-capture inventoried files remain unchanged.
Only publication documentation and new scoped attributes/hashmanifest created or
edited during finalization. No production/firmware defect found or code changed.

Actually rerun:45 comparator/parserpytestPASS0.28s; physical comparator output
byte-identical to originalJSON/CSV; plotting to separate deriveddirectoryPASS,
allfourPNGbyte-identical, Pillowformat/dimensionsPASS,allfourvisuallyreviewed.
All151frozen,170protected,206pre-capture and19publication-input hashesPASS;
embedded/local buildaudit/sourcehashes,bitstream/repack equality,originalroute
Fmax/resources,signoffverification-sourcehashes and crosssimresults agree.
Registergenerator--checkPASS,bashsyntaxPASS,PythonASTPASS,publicMarkdownlinks,
secret/privatehome-path/generatedfile scanPASS,diff--checkPASS.
Isolated public-only export:SHA256SUMS,physicalcomparison,plotregeneration and
45testsPASS0.29s, no privatebuildfiles needed. No hardware/USB/JTAG/I2C access.

Recorded preparation results reviewed, NOT rebuilt/rerun:247testbaseline,
strictlint/reset/cross/formal133assertions49covers,adapter8assertions6covers,
Verilator/Icarus20010samplecapture plusboardtop, Yosysgeneric/Nexus,nextpnrroute,
Oxideroundtrip. Finalbuild4315COMB1552FF3EBR108.201690674MHz,+74.091333566ns@12MHz.
No new synthesis/routing/bitstream or firmwarebuild during publication.

Originalcompact physical evidence suitable for direct public inclusion:no
credentials/privatehome paths; boardserial/acquisitiontimestamp retained for
provenance. Originalfiles unchanged, no redaction. Largebuild/logs/intermediates,
virtualenv/caches,privateguidance/memory and absolute-path localvisualaudit remain
ignored locally. Rootignore/attributes frozen:retain unchanged, explicitly stage
only reviewedreports; newreports/.gitattributes preserves their originalbytes.
Private allowlist/inputhashes/public-export/check logs/commitbody retained under
reports/git_hygiene/milestone6_3b. No unrelatedwork discarded.

Git publication status at this pre-commit entry:verificationcomplete, reviewed
scope ready for user-authorized commit/push on existingmaster/origin; no newSHA
exists yet. Final response/Git history will report actualSHA andpushstatus after
execution. Do not edit memory again merely to insertSHA and dirtypublicfiles.
Limitations:first1024of10000only,nominalclock,no physicalend/repeat/fullchirp,
analogRF,spectralpurity,phasenoise,400MHzbandwidth orall-configurations proof.
Next6.4:specifyruntimecommands/transport,shadowatomicCOMMIT andbusy/repeat/abort
semantics plus independenttests first. No6.4implementation begun.

## 2026-11-23 — Milestone 6.4A runtime configuration architecture

Architecture investigation COMPLETE; implementation NOT STARTED. Read AGENTS.md
and complete memory using the retained full bounded reads of lines1–3378 in this
conversation plus the subsequent publication entry through3441. Inspected clean
master at34fdd8a233282df7633eec7b379020163212693a, matching the local origin/master
reference. Prior6.3B publication is complete at that real commit (the earlier
pre-commit entry remains historical). No fetch/network/hardware operation here.

Created reports/milestone6_4a_runtime_configuration_architecture.md: current
capability matrix, source-backed constraints, communication alternatives, proposed
mailbox/protocol/MMIO/reset/capture architecture, firmware/host work, resource
considerations, verification plans and ordered6.4B tasks. Only report and this
private memory changed. Both remain ignored under existing repository policy.
No RTL/firmware/model/test/build changes, implementation, staging, commit or push.

Key findings: existing CSR shadow/atomicCOMMIT supports runtime parameters but
6.3B firmware configures once then loops forever; current capture_i2c accepts
only two pointerbytes and reads, no command-data write path. Existing CPU system
has no input command port. NCO tuning pair is unused in chirp build; MODE and
purity are elaboration selections. Zero-step repeating chirp gives constant
frequency with chirp semantics, not a dynamically selected dedicated tone core.
RUN_ENABLE pauses/holds I/Q and clears valid; it does not clear BUSY or stop a
repeat. COMMIT cannot succeed while an unfinished/repeating chirp is busy, even
paused. Natural one-shot completion permits reconfiguration; repeats need reset.
No production defect found. Existing contracts remain authoritative.

Recommendation: separate board-specific runtime composition using unchanged
VexRiscv,CPU memory/adapter,controlledchirp andcapture_store. New writable I2C
transport at0x2A/25kHz over existingFT2232HchannelB; no directhostWBmaster.
New CPU DBus interposer decodes proposed0x40020000page; preserve oldROM/RAM/CSR/
mailbox decode and one-owner responseordering. Polling runtimefirmware alone
writes existing waveformCSRs. Initialnominal12MHz compactchirp only. Need one
later runtimeimage build/manualdeployment; thereafter parameterupdates require
no reprogramming. No seamless active-repeat or phase-preserving retune claim.

Proposed wireprotocol: retainRFC1 0x0000–0x100F andCP63at0x1100; addRT64status
0x1200,64bytecommand0x1280,128byteresult0x1300; allproposal,notcurrentABI.
Completeframe+STOP publication,firmwareCRC32/envelopevalidation,immutablemailbox,
fulltuples,session/sequence/deduplicatedretry,coherentsnapshots andseparatecommand/
waveform/capture status. Rejectwritesaliases/truncation/busyqueue. I2CACK isnot
executionACK; WishboneACK isnot semanticCOMMITsuccess. CheckCSRsequence/errors.

Explicit ABORT_RESET uses new guarded local reset of controlledwaveform/CSR only,
withWBdrained,CPU/transportalive; resetsphase/config/CSRsequence andadvancesnew
epoch. APPLYidleonly; SET_RUNpause/resume distinct. RESTART_CAPTURE validates,
resets/configures,armsbeforeSTART andcapturesphasezero withlength>=1024.
Keep capture_store unchanged, addindependentreset/disarm andfrozenmetadata,
capturegeneration/downloadlock; neverlabeloldRAMwithnewconfig. Preserveoriginal
readers/comparator and6.3Bevidence; addruntimecomparatorusingcapturedtuple/phase.
Rejectmutationduringcaptureunlessexplicitlyaborted; lockpreventsrearmduringread.
Replacement caninterruptoutput; failuresafterresetdonotrollbackoldwaveform.

Firmwareproposal newprofile,existingboard_demo/startup/linker untouched; retain
4KiBROM/1KiBRAM/512bytestackbudget pendingactualfitaudit. NoGUIimplementation:
firstCLI/library,GUIlaterclient. AlternativesUART(existingboardstudyDNIlinks),
separateI2Ccommandaddress,directWBmaster,SPI/JTAGconsidered; reuseI2Cpreferred.
Baseline4315COMB1552FF3EBR/Fmax108.201690674MHz/+74.091333566ns@12MHz historical,
notproposeddesignmeasurements.25kHz64payloadbytes23.04ms;double4112read>=2.96064s
beforeoverhead; control/snapshots,notstreamingorhostdeterministictrigger.

Actualchecks:all244trackedfilescomparedbyte-for-byteagainstHEADPASS; original
physicalCSV/BIN/statusmanifesthashesPASS;reportrelativelinksPASS;gitdiff--check
PASS. No numericalregression,simulation,lint,synthesis,route,firmwarebuild or
FPGAprogrammingrerun:architecture-only. Plansrequireindependentprotocolmodel,
realCPUVerilator/Icarus,exactwaveforms/capture,negative/retry/reset/ownershiptests,
existing247signoff/formal plusnewproperties,strictlint,firmwarefitandRV32Iaudit,
Yosys/Nexus12MHzroute/pack beforeseparatelyauthorizedownerphysicalverification.
Next:6.4B freezeprotocol/state/reset/capturecontracts,thenimplementandverifynew
mailbox/transport/interposer+pollingfirmware incrementally. No6.4Bworkbegun.

## 2026-11-24 — M6.4B.1 runtime communication, implementation checkpoint

Read project instructions, full memory and M6.4A architecture before edits.
Started clean master at34fdd8a233282df7633eec7b379020163212693a. All244 tracked
baseline files remain byte-identical; original production RTL, canonical CPU,
CSR ABI, board-demo firmware, capture modules/evidence and original bitstream
SHA9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb preserved.
No hardware/USB/FTDI/I2C access, programming, staging, commit or push.

Implemented new fpga/lifcl40/runtime_config/{runtime_i2c,runtime_mailbox,
runtime_system,runtime_core,runtime_top,runtime_sim}.sv plus separate build/audit/
sources/README, firmware/runtime/control.c and scripts/build_runtime_firmware.py,
host/runtime_protocol.py, scripts/run_runtime_sim.py and verification/runtime/.
Protocol version1 specified before implementation in docs/runtime_protocol.md.
Report: reports/milestone6_4b1_runtime_communication.md; local evidence directory
reports/milestone6_4b1/. Existing ignore rules unchanged.

Selected M6.4A separate-address alternative: commands0x2B, unchanged capture0x2A.
64-byte LE request, BE16 pointer, CRC32, session64/sequence32, full config tuple;
128-byte result/status snapshots. MMIO40020000 interposes native DBus, retaining
old memory/Wishbone paths. OPEN/APPLY/START/SET_RUN/STOP/RESTART/CLEAR; firmware
alone writes CSRs and checks atomicCOMMIT. STOP/RESTART reset only waveform/CSR
for4edges after drain; CPU/mailbox/transport/capture remain alive. Phase-zero
restart is deliberately discontinuous. First capture freezes until global reset;
mutations reject while capturing, short first starts reject. Dynamic capture
rearm/generation/read locks deferred toB.2. Session replacement needsglobalreset.
Final review added a documented read-only status alias at1280–12FF: address+R
restarts a coherent status snapshot, allowing repeated polls while newcommands
NACK. This refinement was documented before its RTL edit.

Runtime firmware2576bytes/644RV32I instructions,304B BSS, deterministic double
build; unchanged4KiBROM/1KiBRAM. Strictlint,generic/mappedYosys,nextpnr12MHz,
Oxidepack/unpack/repack and ROM/pin/source audits PASS for finalstatusaliasimage:
16323COMB6331FF3EBR160RAMW; Fmax69.700981MHz,+68.986333ns derivedsetupmargin.
Unprogrammed runtime.bit SHAe565fefa5f8ce7f0440fcd42f594e9aa45f7dc46294bfb1bcd0a7d16db77e502.
Existing247-testbaseline PASS;48codec+38originalparser/comparator tests PASS;
originalCPUcaptureVerilator2tests PASS; originalphysical1024sampleoffline recheck
PASS, still explicitly owner-provenance-required, not newhardwarevalidation.
Earlier realCPU dualsim runs passed2641077exact samples with9starts; subsequent
Verilator revision passed too. Final status-alias dualsim runs are IN PROGRESS
at this checkpoint: verilator_status_signoff andicarus_status_signoff. Server
restart interrupted earlier finalruns; logs preserved, not counted asPASS.
Do not treat this checkpoint as finalmilestone signoff; await both finalresults.
Remaining: audit finaldualresults, update report/finalmemory, integritycheck.

### M6.4B.1 completion — supersedes in-progress checkpoint above

Final offline gates COMPLETE/PASS. Final Verilatorclean_signoff and
icarus_status_signoff processes both exited0. ActualVexRiscv executed28terminal
commandresponses,10atomiccommits/STARTs,11localwaveformresets. Each simulator
compared2291433validI/Q samples against independentControlPlane/ChirpModel/LUT,
withzeroI/Q/valid/chirp-start/chirp-end mismatches. Bus-derived starttuples match
hostconfirmedtuples; nominal12MHz/25kHz ratio statusread and repeatedbusy status
polling PASS. Fullfirst1024legacycapture exactlymatched and remainedfrozen through
reconfiguration. ScenariosA–I, pause/busy,CRC/short/long/timeout/alias/retry/stale,
negative/minimumstep,one-sampleduration andinjectedresettimeout recovery PASS.
Cross-simulator functional JSONfields identical. Verilator counted5047340cycles,
Icarus5047339: onefinalidleedge fromawaitedtestcleanup, explicitlyisolatedby audit.

One priorVerilatorrun producedfunctionalPASS thennativeexit-11 atshutdown, so
wasnotcountedascleansignoff. Finaltestharness awaitsclocktask completion andbounds
unusedDBustrace; cleanrerun PASS. Exactnativecrashcausewasnotestablishedfroma
backtrace. Icaruscleanexitusedthepriorcleanupharness, archivedlocally; functional
assertions/protocol/firmware/RTL wereidentical. Server-interrupted anddevelopment
failurelogs preserved; nonecountedasfinalPASS. Newfullformalproofnotclaimed;
historicaladapter8assertions/k5proof reviewed, notrerun.

Finalreport includesprotocol,MMIO,firmware/resetcontract,simcounts,resource/timing
comparison andknownlimits. Buildnumbers/hash remainthose incheckpoint above.
No hardwareoperation,programming,commit,pushorGUI work. No productionfilechanged.
Limits: phasejump onrestart; firstcaptureonly/no rearm or dynamicprovenance;
commandstatuslive butCSRresultscompletion snapshots; onependingcommand/lastretry
cache; same-sessionreconnect only; trustedrespondingbus assumed; register-based
mailbox/snapshots consume50.6%COMB. Physicalruntime verification stillNOTPERFORMED.
NextM6.4B.2: capturegeneration/frozenmetadata,rearm/downloadlocking,runtime-aware
comparison, richerstatus andserializedhostclient/retry tests beforeseparately
authorizedownerphysicaldeployment. Preserve12MHz/pins; GUIlater.

### M6.4B.2 implementation checkpoint (offline; signoff pending)

Read the required instructions, architecture, B.1 report and protocol completely.
Branch master remains at 34fdd8a233282df7633eec7b379020163212693a. All 266
starting protected files (including uncommitted B.1 work) matched their initial
hashes before this memory update; snapshot in reports/milestone6_4b2/.

Frozen additive contract: docs/runtime_capture_protocol.md. OR64 v1 commands
1–7 and RFC1 unchanged; new CAPTURE8/LOCK9/RELEASE10/ABORT11. RC64 metadata at
0x2A:0x1200 ties phase-zero 1024-sample captures to accepted session/configuration
sequence, actual CSR sequence and waveform reset epoch. Download lease 60 nominal
seconds, revoked on expiry; acceptance requires exact-ticket RELEASE, so expired
locks never silently validate provisional data. Only explicit BEGIN replaces data.

Added separate runtime_capture top/core, capture_session wrapper around unchanged
capture_store, copied command mailbox/I²C modules with constant-index bank writes,
separate firmware/runtime_capture/control.c and reproducible firmware builder.
Original B.1 sources, production DSP/CSR/CPU, legacy firmware/capture/evidence and
reference models unchanged. New firmware fits: 3404 code bytes, 304 BSS, 4096 ROM.
New host codec/client and runtime comparator use injected transport only; no USB
imports or physical adapter. Evidence remains explicitly SIMULATED.

Completed so far: strict lint PASS; capture ownership unit assertions PASS, clean
Verilator rerun and Icarus PASS; 247 baseline tests PASS; original Verilator CPU
capture 2 tests PASS; legacy parser/capture checks 40 PASS; host/protocol/error
checks 99 PASS. Full repeated runtime CPU simulations are IN PROGRESS on both
simulators; first Verilator development run matched 8 captures but failed the
interrupted-read recovery test. Test host attempted STOP after ACKing a byte while
target could hold SDA low; revised transport explicitly bus-clears before retry.
Original failed log retained. An earlier ownership run reported PASS then native
Verilator exit -11 at shutdown; explicit clock coroutine cleanup rerun exited0.
Exact native crash cause not established. Python test collection name collision
and an evidence-path validation test failure were fixed; earlier logs retained.

B.1 resource investigation: 4747 of 6331 FF attributed to command interface plus
mailbox; CPU ROM mapped to logic, CPU RAM/register file to distributed RAM; three
EBRs were waveform LUT and capture RAM. Mapped-name attribution is approximate
after optimization, not isolated marginal cost. New metadata uses inferred RAM;
new full synthesis/routing/timing/packing have NOT YET completed. Do not claim
B.2 acceptance until final dual-simulator and build audits complete.

No hardware access, programming, commit, push or GUI work. Continue the running
CPU tests, resolve failures, run new build/audit and cross-simulator evidence
comparison, complete milestone report and replace this checkpoint with actual
final status.

M6.4B.2 checkpoint update: full Verilator serial workflow now clean PASS, nine
exported captures / six distinct tuples / 9216 complex samples, all exact. New
focused real-CPU abort/duplicate recovery passes on both simulators (two extra
parameter tuples, 2048 direct capture-RAM samples each). Original CPU capture
passes two tests on each simulator; host/protocol signoff is now 100 PASS.
New build/audit PASS: 13370 COMB, 6674 FF, 4 EBR, 160 RAMW; estimated Fmax
83.7240448 MHz, +71.3893332 ns derived setup margin at 12 MHz. Candidate unprogrammed
runtime.bit SHA256 d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa.
Sources/ROM/pins/open-drain/pack-unpack-repack audited; all build evidence archived
under reports/milestone6_4b2/build-*. Full Icarus serial run cpu-icarus-01 remains
IN PROGRESS (exec session 69796); do not claim final B.2 acceptance yet. After it
exits cleanly, run scripts/audit_runtime_capture_sim.py against cpu-verilator-02
and cpu-icarus-01, export comparisons, complete report/memory and final preservation
check. No hardware operations or Git mutation. Physical transport adapter remains
a later separately qualified integration task; this host client uses injection.

### M6.4B.2 completion — supersedes pending checkpoints above

OFFLINE VERIFIED. Final full serial Verilator (cpu-verilator-02) and Icarus
(cpu-icarus-01) processes both exited zero. Each used one actual VexRiscv firmware
image for six waveform tuples and nine exported 1024-sample captures. Each
compared 9216 complex samples exactly, including valid/start/end flags, with zero
alignment offset and zero maximum/RMS I/Q error. Cross-simulator sample bytes,
metadata and checked acknowledgements match exactly. Icarus took 2498.44 seconds;
Verilator 541.71 seconds. Additional actual-CPU abort/duplicate tests passed on
both simulators: two additional tuples and 2048 direct-RAM samples per simulator.
Total distinct tuples eight; 11264 complex samples per simulator / 22528 across
both executions, distinguished as 18432 serial-download plus 4096 direct-RAM
observations. All are SIMULATED, never physical acquisition evidence.

Final gates: 247 baseline tests, 100 host/protocol tests (including 48 original
runtime codec tests), 40 legacy parser/capture tests; original CPU capture two
tests per simulator; capture owner unit, full runtime and focused recovery all
PASS on both simulators. Current comparator rerun on every saved serial capture;
comparison JSON and exact derived CSVs saved separately. Earlier native Verilator
shutdown crash and interrupted-read/host-test failures remain archived, not erased
or counted as passes. Full B.1 real-CPU signoff was reviewed, not rerun in entirety.
No new full formal proof or long-duration soak claimed.

Build/pin/ROM/source/pack-unpack-repack audit PASS. LIFCL-40-9BG400C at nominal
12 MHz: 13370 COMB, 6674 FF, 4 EBR, 160 RAMW. Relative to B.1: -2953 COMB,
+343 FF, +1 EBR. Estimated routed Fmax 83.7240448 MHz; derived setup margin
+71.3893332 ns. Metadata maps to one EBR; CPU ROM remains logic, CPU RAM/register
file distributed RAM. Firmware 3404 code bytes, 304 BSS; static disassembly review
indicates maximum direct-call stack 368 bytes (not dynamic high-water testing).
Candidate unprogrammed build/lifcl40/runtime_capture/runtime.bit SHA256:
d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa.

Implementation inventory and complete results:
reports/milestone6_4b2_runtime_capture.md; contract docs/runtime_capture_protocol.md;
reproduction fpga/lifcl40/runtime_config/CAPTURE_README.md; machine-readable audit
reports/milestone6_4b2/offline_signoff.json. Additive capture wrappers, separate
firmware profile, Python codec/client/comparator and tests only; all 265 other
starting protected files and both original bitstreams preserved. No changes to
production NCO/chirp/high-purity/CSR, canonical VexRiscv, original firmware,
reference models or physical evidence. Existing uncommitted M6.4A/B.1 work retained.

Limits: first 1024 phase-zero samples; no phase-continuous capture or analog RF
claim. Capture error can follow an already committed configuration, so it does
not imply rollback or automatic waveform STOP. Locks require exact-ticket RELEASE;
expiry revokes rather than silently validates downloads. Session persistence is
required for reconnect; a known FPGA/global reset requires a fresh session. Fatal
sticky bus faults retain B.1 global recovery requirements. No physical transport
adapter or elapsed physical lease qualification is supplied; host transport is
injected and unit/cocotb tested. Documentation contains the exact future owner
programming candidate/hash and transaction procedure, conditional on separate
physical-transport qualification and authorization.

No hardware access, programming, physical I²C, USB changes, commit, push or GUI
implementation occurred. Branch master remains at
34fdd8a233282df7633eec7b379020163212693a. Next: separately qualify the physical
FT2232H channel-B adapter/recovery/deadlines, then owner-supervised one-image,
multiple-configuration physical capture using the existing audited candidate.
Do not infer physical verification from these offline results or start the next
milestone without a new request.

## M6.4A/B.1/B.2 Git publication checkpoint preparation — 2026-11-29

Explicit owner authorization covers creating the milestone commit and normal push
on existing master/origin. Fetched origin: HEAD and origin/master both remained
34fdd8a233282df7633eec7b379020163212693a, no divergence. No hardware access.
Read project instructions/memory and the architecture, implementation and frozen
protocol reports. All 244 baseline tracked files were compared byte-for-byte to
that commit; unchanged, including production RTL/CPU/models/old firmware/evidence.

Publication set: 46 additive runtime source/spec/test/build files, three milestone
reports, original compact B.1/B.2 audits and results, all 18 final SIMULATED serial
acquisitions, and a clearly identified derived public regression summary. New
reports/milestone6_4b2/publication/README.md explains public versus local artifacts,
reproduction, historical versus fresh checks and next physical qualification.
The B.2 report gained a publication pointer and explicit OFFLINE VERIFIED —
PHYSICAL RUNTIME VERIFICATION NOT PERFORMED statement; no implementation changed.
Original raw XML/logs/builds remain unchanged locally. Public regressions.json
omits workstation hostname/suite timestamps, retaining per-test results and source
hashes. local-artifacts.json inventories excluded original artifacts by SHA256.
AGENTS.md and PROJECT_MEMORY.md remain private and ignored, never force-added.

Fresh checks: 138 host/protocol/legacy CPU-parser tests PASS (100+38), repeated in
isolated export with only baseline plus publication files (138 PASS again).
Both firmware profiles regenerated in that export with exact archived ELF/ROM/
payload hashes. Strict capture Verilator lint PASS there. Current runtime comparator
rechecked all 18 serial captures / 18,432 complex samples, no I/Q/flag errors or
alignment adjustment; cross-simulator bytes/results identical, also in export.
B.1 saved CPU command/numerical audit PASS across both simulators. Original local
full offline signoff audit PASS before publication documentation edits, including
build source/image hashes, 265 preserved starting files and original bitstreams.
Historical 247 baseline, 100 protocol, 40 parser/capture, CPU/session/recovery and
long two-simulator gates are reviewed evidence, not newly rerun simulations.
Historical B.2 total remains 22,528 exact complex comparisons including 4,096
additional direct simulated RAM samples; 13,370 COMB / 6,674 FF / four EBR,
83.724 MHz estimated Fmax, +71.389 ns at 12 MHz. No synthesis/route rebuild needed.

The old audit_runtime_capture_signoff.py is deliberately preserved as a local
pre-publication snapshot auditor requiring baseline HEAD/private/local artifacts.
The public inventory and portable capture audits are documented for post-commit
and fresh-clone integrity. Failed development logs remain local and hash-inventoried.
Known limitations remain: phase-zero prefixes only, no qualified physical adapter,
single persisted session, no runtime physical or analog RF claim. Next M6.4C:
review bounded FT2232H transport/recovery first, then separately authorized owner
programming and six-configuration physical capture on one image.

Commit/push status at this pre-commit memory update: checks completed or final
publication inventory review underway; commit and normal push authorized and pending.
Do not record a speculative SHA. Actual commit SHA and remote synchronization will
be reported after Git operations; no post-commit tracked memory edit is needed.

Publication completion: commit 879ad5f0f80cb9830b9a7b913fe0f3a774473016,
"Milestone 6.4B.2: Add VexRiscv runtime waveform control and capture", created
with 279 additive files and pushed normally to origin/master. GitHub refs/heads/master
was independently queried and matches that full SHA. Committed inventory hashes
match all baseline/checkpoint files. No baseline file changed or milestone source
was omitted. Original M6.3B physical evidence offline comparison also reran PASS:
1024 samples, all five mismatch counts zero, alignment zero, raw/CSV exact;
owner provenance is still required, not independently authenticated hardware.
Memory stays ignored; this completion note does not dirty the tracked tree.

## 2026-11-29 — M6.4B.2 multiple-waveform visualization

Read AGENTS.md and complete 3772-line memory (bounded reads recovered truncated
output), inspected clean master at published879ad5f0f80cb9830b9a7b913fe0f3a774473016.
This is visualization only; no hardware/USB/I2C access, RTL/firmware/model edit,
new simulation/synthesis/route, staging, commit or push.

Added analysis/plot_runtime_captures.py and reports/milestone6_4b2/visualizations/
README.md, visualization_audit.json, five high-resolution PNGs:
fig01_multiple_frequency_configurations.png; fig02_fmcw_chirp_comparison.png;
fig03_numerical_error_across_captures.png; fig04_capture_generation_timeline.png;
fig05_engineering_summary.png. Figures1–4 2400x1500; summary2400x1350, dark navy.
All carry OFFLINE RTL SIMULATION — PHYSICAL RUNTIME VERIFICATION PENDING.

Uses only final clean cpu-verilator-02 and cpu-icarus-01 acquisitions00–07 and
recovered:18 complete captures,6distinct tuples,18432complex samples. Publication
inventory source/evidence SHA256 checked before/after; existing comparator checks
CRC/metadata/session/generation/configuration/lock-release proof/raw double-read,
then fresh comparisons must equal archived PASS reports. Plotter separately
regenerates independent ChirpModel references (nco_lut/nco quantizer), no RTL LUT
read, phase fitting, normalization, interpolation or synthetic measurement data.
All18 arrays and flags exact; I/Q/valid/start/end mismatches0, alignment0,
maximum/RMS I/Qerror0; both simulators' saved metadata/samples identical.

Tone overlays:W0=178956971/357913941/715827883,step0,length10000,repeatON,
approximately500kHz/1MHz/2MHz at nominal12MHz; G1/C1,G2/C4,G3/C7. Chirp overlay
G4/C10:178956971,+53687,10000,repeatON. Stats/table also include
G5/C13:178956971,-12000,4096,repeatON and G6/C16:357913941,+12345,1024,repeatOFF;
repeatsG7/C19,G8/C22,G11/C39. Timeline uses saved CAPTURE/LOCK/RELEASE request
sequence numbers, not invented elapsed timing; documented unexportedG9 probe and
G10timeout gap is explained, never drawn as waveform. All phase-zero/outputenabled.

Time axes index/12MHz, explicitly nominal sample time, not accelerated10ns simulator
elapsed time. Tone windows0–95,summary0–71 contiguous real samples; chirp shows
all1024 plus0–95 detail. Full programmed frequency ramp calculated from tuning
words, uncaptured region dashed and prefix shaded; not I/Q-derived frequency or
full10000sample capture. Saved prefix spans85.25us /1024slots85.333us nominal.
Other direct-RAM recovery4096samples have no exported arrays and are not plotted
or counted; broader historical22528 count is not the plotted18432 count. Earlier
failed/interrupted campaigns excluded; prior evidence remains unchanged.

Plotter ran twice PASS; initial footer crowding corrected, regenerated five PNGs,
visually inspected all five and rereviewed changed waveform/summary layouts.
Pillow format/dimensions/hash checks PASS; Python AST andgitdiff--checkPASS.
Existing100 host/protocol tests rerunPASS0.14s. Final input hashes/reference arrays
and PNG audit rechecked PASS. No DSP/FPGA tests or synthesis rerun for plotting.
New source untracked, derived reports ignored by existing policy; no existing
tracked file modified. Memory remains private/ignored. Next: owner visually
reviews these plots before separately authorized M6.4C physical qualification.

## 2026-11-30 — M6.4C.1 FT2232H transport preparation

OFFLINE SOFTWARE VERIFIED — PHYSICAL TRANSPORT NOT YET TESTED.
Read AGENTS and complete project memory (prior complete read plus all newly
appended history), runtime command/capture protocols, Client/codec, CAPTURE_README
and B2 report. Inspected master879ad5f0f80cb9830b9a7b913fe0f3a774473016.
Preserved existing untracked analysis/plot_runtime_captures.py and its derived
visualizations. No tracked baseline file changed; no hardware/USB scan or open,
physical I2C, programming, RTL build, firmware/constraints/model change, commit or
push occurred. All actual USB calls were substituted with mocks in tests.

Added host/ft2232h_transport.py: exact Client async API, explicit open only, fixed
ftdi://ftdi:2232h:OWNER_SERIAL/2 at25kHz, 0x2A capture/0x2Bcommands, BE16pointer and
unchanged64byte command/STOP. Ordinary reads use PyFtdi exchange repeatedSTART;
pending status alias uses addressR only with known pointer state. Raw4112byte
reads are single exchanges, exact lengths checked. Reserved read regions only,
no generic GPIO/writes. No PyFtdi/USB import at module import or construction.
CLI noargs/--help inert; --identify explicitly opens hardware in a future owner
session, reads RCAP+firmwarestatus only, closes; no OPEN/CAPTURE/waveform commands.
Added host/requirements-ft2232h.txt (inspected0.57.2/PyUSB1.3.1),
verification/transport/test_ft2232h.py, and ignored local report
reports/milestone6_4c1_transport_preparation.md plus reports/milestone6_4c1/ logs,
saved-evidence-audit.json, preservation.json and help outputs.

One asyncio bus lock and spawned worker containing synchronous PyFtdi calls.
Default open10s/operation5s, separatelyboundedqueue5s, terminate/kill reap waits
0.2s each. Normal close calls controller.close. Stalled/cancelled/short/USB-failed
operation invalidates adapter; never allows subsequent overlapping USB operations.
NACK explicit, oneattempt only (PyFtdi set_retry_count(1)), no hidden commandretry.
Existing Client pending bytes/session retained; only caller may explicitly retry
identical request after reconciliation. No changes to existing Client/protocol.

Important limits: forcedprocess exit cannot guarantee STOP/electricallyidlebus or
cancel a firmware-accepted command. Public PyFtdi GPIO cannot use reservedI2Cpins;
no qualified nine-clock SDA-released busclear implemented. recover_bus closes and
raises RecoveryRequired, never fakes recovery or uses privateMPSSE/bitbang.
Unknownalias afterreconnect is rejected; normalstatusread leavespointer127f (last
NACKedbyte doesnotincrement), not1280. No automatic reconnect/sessionjournal or
resumeddownloadorchestrator. One Client/eventloop/exclusivebusowner required.
Expiredlock and interrupteddownload never finalize evidence; exactlockticket/G/C
recovery/newlock+twofullreads required. Physical USBperbyte gaps versus10msRTL
inactivitytimeout, actualdownloadlatency versusclientdeadline/60slease, electrical
busclear and disconnectqualification remain future owner work.

Verification actually run: initial31adaptertestsPASS; intermediate140combinedPASS;
final142PASS (42new + existing100 host/protocol tests), final5.65s in
reports/milestone6_4c1/offline-tests-final.log. No failing run. Tests cover framing,
addresses, repeatedSTART mapping, no-pointeralias, unknownalias, retries, recovery
order, queue/timeouts/cancellation, mockUSBdisconnect, close/openfailure, invalid
inputs, inertimport, realClient LOCK/double-read/RELEASE+independentcomparatorPASS,
SIMULATEDtemporaryevidence, expiredticket and incompletedownload notsaved.
CLI --help and noarguments ran withoutopeninghardware; ASTparse/docslinks and
gitdiff--checkPASS. No RTLsimulator/synthesis rerun for Python-only work.

Fresh saved-evidence auditPASS: cpu-verilator-02/cpu-icarus-01 9exportedcaptureseach,
6distinctconfigs,18432complexsamples, allI/Q/controlmismatches0,alignment0; fresh
reports matcharchivedresults and bothsimulators'bytesmatch. Not newRTLsimulations
orphysicaldata; broader historical22528count notclaimedrerun. SHA256all244baseline
and278checkpointfilesPASSunchanged (522total), including productionwaveform,
canonicalCPU,firmware,models,originalM6.3Bphysicalevidence andB2simulationevidence.

Next exact physical step: owner separately confirms alreadyloaded auditedB2image,
exclusivechannelBownership andidlebus, then runs
.venv/bin/python -m host.ft2232h_transport --identify
as a separatelyauthorizedhardware session. ExpectRCAPv1/1024/128 andready1/fault0.
Stop onNACK,timeout,badidentity,busy/unknownsession,stuckbus; no automaticreplay or
programming. Report includes subsequent owner-controlled transport/capture
qualification and stopconditions. Memory/reports remain ignored/local; no stage,
commit,push or nextmilestone implementation.

## 2026-11-30 — M6.4C.2 status framing investigation

Owner reports SRAM programming runtime_capture/runtime.bit successful, followed by
2 physical --identify failures ValueError status framing after RCAP decode.
Local bitstream hash checked matches d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa;
loaded image and programming are owner provenance, not independently authenticated.
No physical access/programming occurred in investigation, no commit/push.

Inspected adapter/Client/decoder, runtime target/core/top/mailbox, legacy target,
PyFtdi0.57.2 exchange/prolog/read/ACK implementation, firmwareREADY write,
existing serial cocotb tests, capture.pdc, frozen protocol and preparation report.
Magic RT64/version1 combinational independent of firmware-ready; globalreset
clears otherfields. AddressW readiness mailboxpending, not CPUready. Nominal12MHz,
25kHz normal read syntax correct; no reproduced off-by-one/snapshot/pointer fault.

Added host/identification_diagnostics.py, minimally wrapped only Client.identify
RCAP/status decodes. ValueError now adds address/register, expectedsig/length,
actual length, atmostfirst16hex, allzero/allFF, known signatures/offsets inprefix.
No decoder/wire/API semantics changed, no arbitrary memory dump or retry.
Added verification/status_framing/test_diagnostics.py (8cases), status_tb.sv and
Icarus pytest driver test_status.py. Bench instantiates unchanged runtimeI2C,
realmailbox and legacyI2C together, RCAPcontentstub and emulated MMIOREADYwrite;
not CPUfirmwareexecution. FPGAperiod83.334ns, SCLhalf20us, repeatedSTART,
ACK/NACK/full128reads, two consecutive RCAP+statussequences, differenthostpauses.

Confirmed offline: 0/100us/9ms pauses afterreadaddressACK and1ms beforebyte32
produce exact128bytes anddecoderPASS. 11ms afterACK produces128FF andsame
statusframingerror;11ms beforebyte32 yields96FFtail andversion/reservederror.
Runtime target120000cycle~10ms interedgewatchdog releasesSDA/discardsstate;
legacy0x2A hasnotimeout. Plausible USBpause cantherefore explain RCAPpass/statusfail.
Physical rootcause UNCONFIRMED withoutactualbytes/line trace; timeout candidate
LIKELYmechanismworthchecking, not assertedcause. No runtimeRTL correction justified
or applied. Any futuretimeoutchange needsseparatecandidate/recoverytesting.

Tests actuallyrun: initialbench mixednetdeclaration syntaxerror caused6setuperrors,
logpreserved rtl-tests.log; correctedbenchonly,6PASS54.38s; finalRCAPchecksadded,
6PASS54.16s rtl-tests-final.log. Verilator --binary --timing samebench all6schedules
byte-identicalDATA/DIAGNOSTIC toIcarus. Compilewarningsretained, notlintsignoff.
Python150PASS5.63s (8newdiagnostic+42adapter+100existinghost/protocol).
Publicationinventory521unchangedfiles, onlyclientdiagnosticsmodified among522;
productionRTL/CPU/firmware/models/constraints/evidence unchanged, bitstreamunchanged.
gitdiff--checkPASS. No FPGA synthesis/route orfullCPU regressions rerun.

Report reports/milestone6_4c2_status_framing_investigation.md; logs/rawSIMULATED
busresponses/preservation.json inreports/milestone6_4c2. ExistingC1 andvisualization
uncommittedworkpreserved. Next ownerstep onidleexclusivebus andsamecandidate:
.venv/bin/python -m host.ft2232h_transport --identify
Runonce andretain enrichedfailure/output; ideallyrecordSCL/SDAincluding0x57ACK
andinterbytegaps. No waveformcommand/reprogramming. Stoponstuckbus/NACK/timeout;
no automaticbusclear/retry. Do notchangeRTLuntilphysicaldiagnostic distinguishes
FFtimeout,zero/unmappedpointer,shifted/wrongsignature orotherfailure.

## 2026-12-01 — M6.4C.3 dual-I2C NACK/recovery investigation

Owner reports an additional physical identify failed at0x2A:0x1180 withNackError,
afterprior0x2Bstatusframingfailures. PhysicalcauseUNKNOWN; noSCL/SDAcapture or
failedACKphaseavailable. ReadAGENTS, retainedcompletepriorhistory andrereadlatest
C1/C2memory, bothI2Ctargets/core/top,hostadapter/client,C2report andPyFtdiACKpaths.
PreservedexistingC1/C2/visualizationwork. NoUSB/FTDI/I2Chardwareaccess,programming,
RTL/firmware/constraints/adapterchanges,bitstreamreplacement,commit orpush.

Added verification/dual_i2c/dual_tb.sv,test_dual.py and
reports/milestone6_4c3_dual_i2c_recovery.md withlogs/preservation under
reports/milestone6_4c3. SameunchangedtwoI2Ctargets+realmailbox,wiredANDbus,
83.334nsFPGAperiod/20usSCLhalfperiod,RCAPfixture/MMIOREADYteststub(noactualCPU).
Full16RCAP/128statusbytechecks,other-targetreleasechecks,actualSTARTcounters,
perbyteACKsourceprobe,globalreset+bothidentificationsaftereverycase.

CONFIRMEDoffline: interruptedreadholdingzero canmaskattemptedSTART. Cases1/12
(old2B) and3/13(old2A) showneithertargetseesnewSTART, olddatabitfalselyACKs54,
thenpointer11NACK. ThisreproducesaNACKduring0x2Aidentifyexchange,butNOTproofof
ownerphysicalcause. 2Bwatchdogreleasesafter~10msquietwithrunningclock;legacy
hasnowatchdogandholds20ms. Normalalternatingtargets/exactreadsPASS; noaddress
collisionunderobservedvalidSTARTs. STOPattemptwhileheldlowmaynotcreateSTOP;
subsequentclocksdatadependentlypermitnewSTART(case4/5),notqualifieduniversalclear.
TrueSTART/STOPresynchronizes;globalresetrecoversboth. Localwaveformresetdoesnot.
C2timeout11ms->128FF->STOP->20msquiet->bothidentificationsPASS(case16), so
runtimewatchdogfailurealonedoesnotexplainlaterpersistent2ANACKonquietclockedbus.

Initialaddress-only16scenariosexplorationPASS114.51s,logskeptinitial/.
Final17IcarusPASS141.99s andall17traceclassificationassertionsPASS. Casescover
normal2A/2B,alternation,read-address/ACKedbyteinterruptions,newSTART,STOP,
partialpointer,repeatedSTART,20msidle,11mslow/highSCLstall,globalresetduringboth
reads,andC2failurechain. Verilator0-15allPASS/exactprobe/recoverylogagreement;
case16addedaftercompilebegan,Icarusonly. Verilatorcompile280.719s,warningssaved;
notproductionlint/synthsignoff. Python150regressionsPASS5.62s. Nofailingsimulation
run; nofullCPU/DSP/synthesis/routeclaimedrerun. AllresponsesSIMULATED.

521publishedfilesunchanged;onlypriorC2clientdiagnosticdiffamong522,bitstream
SHA256d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa
unchanged. NoC3host/productionedit; gitdiff--checkPASS. Memory/reportremainlocal.

NoRTLpatchjustifiedyet. LEGACYwatchdogorcommandtimeoutchangefutureseparate
compatibilitydecisiononly. PhysicalrootcauseUNVERIFIED; interruptedbus/USBpause
plausiblehypotheses,notmeasuredtiming. Nextownerstepidlelineobservationandexact
ACKphasecapture(exclusivechannelB),notblindretries. Ifidle/knownimage,one
.venv/bin/python -m host.ft2232h_transport --identify
withtrace;stoponNACK/stuckbus. Ifstuck,separatelyauthorizedownermanualreloadsame
hashcandidatecanreinitializebothcontrollers;preserveevidencefirst,invalidateall
sessions/locks. PowercyclelosesSRAMandmaybootdifferentflashimage,soverify/reload.
Noautomaticnineclockrecoveryuntilqualified; nohardwarecommandexecutedhere.

## 2026-12-01 — M6.4C.4 one-shot capability diagnostic preparation

Owner reports board powercycle andB2runtime reload; no logic analyzer available.
PhysicalRT64framing/2ANACKrootcauses remainunconfirmed. ReadAGENTS andretained
completepriorhistory pluslatestmemory; inspectedworkingtree,existingadapter,
PyFtdi0.57.2publicexchange andACKexception/STOP/retryimplementation. NoUSB/FTDI
hardwareaccess,reset,programming,RTL/firmware/constraints/bitstreamedit,commit/push.

Created scripts/diagnose_runtime_i2c.py, verification/transport/test_diagnostic.py,
reports/milestone6_4c4_physical_diagnostic_preparation.md. Explicit--execute plus
new--outputpathrequired. Import/noargs/helpinert. FixedOWNER_SERIALchannelB25kHz,
0x2Aonly,BEpointer1180/exact16bytes viaonesinglepublicexchange/repeatedSTART/STOP.
OneattemptPyFtdiset_retry_count(1),workerrejectssecondread/otheraddress/command.
No0x2Bportobtained,noscan,waveform/sessioncommands,busclear,retryorhardware reset.
ReusesC1spawnedprocessdeadline/cleanupmechanics withseparateone-shotworker;
existingadapter/clientunchanged. WorkerrequiresPyFtdi0.57.2.

JSONrecordsfullboundedRCAPresponse(firstatmost16hex),actualcount,outcome
PASS/NACK/TIMEOUT/MALFORMED_RESPONSE/IO_ERROR/CLEANUP_ERROR,open/exchange/validation
stage,requiredversion,monotoniccompleteexchangedurationincludingUSB/STOP,
parentreadcall/totaldurations,cleanup. Exactfailedwirephaseunavailablefrompublic
exchangeexception; noinventedphaseorSCLgaptiming. Forcedtimeoutactualdurationnull,
parentdurationretained. PASSonlyexactRCAPv1/1024/128,notCPU/runtime/waveformproof.
Shortresponsebytespreserved. CleanupfailurecannotPASS; forcedprocessclosecannot
guaranteeelectricalSTOP/idle. ExclusiveoutputcreatedbeforeUSB; existingpathfails
beforeopen. IN_PROGRESSmarkerretainedifinterrupted;notpermissiontoretry.

Offlineinitial11testsPASS2.66s;final163PASS8.70s (13new +150existing). Tests use
mockPyFtdiinsidespawnedproductiondiagnosticworker,neverrealcontroller;success,
NACK,short/malformed,timeout/hang,openerror,cleanup,secondcall/2Brejection,
outputpreservation,exitcode,inertimport/help. AllmockoriginsSIMULATED. CLI--help
onlyexecuted;not--execute. Logsreports/milestone6_4c4/{diagnostic-tests.log,
offline-tests.log,help.txt}. AST/gitdiff--checkPASS. 521publishedfilesunchanged,
onlypriorC2clientdiffamong522;bitstreamhashd6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa
unchanged. NoRTLsim/synthesisrerunnecessary. Prioruncommittedworkpreserved.

PHYSICAL TESTING PENDING. Exactowneronce-onlycommandfromrepositoryroot:
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --output reports/milestone6_4c4/owner-capability-01.json
Ownerresultdoesnotyetexist. SaveJSON/traceback;donotdeletefiletoretryorproceedto2B
automatically. Stoponfailure/knownstuckbus/uncertainownership. No logicanalyzer
requiredtorun,butsoftwaretimingcannotdiagnoseelectricalrootcause. No automatic
recoveryorOSchanges. Reports/memorylocalignored;noGitpublication.

## 2026-12-01 — M6.4C.5 one-shot runtime status preparation

Owner reports successful powercycle/reload andphysical0x2AcapabilityPASS. Read
savedreports/milestone6_4c4/owner-capability-01.json offline: exactRCAPv1/1024/128,
16bytes52434150010000000004000080000000,23915571ns=23.915571ms (~23.92ms).
SHA25613f4a8647e641768db79308b817ba05b72ea664c75ada678dc5fea822c97ca2a
unchangedbefore/after. SupersedesC4pendingcapabilitystatus; acquisition/programming
provenanceowner-reported,numericalfileconsistencycheckedoffline. Earlierphysical
framing/NACKrootcausesstillUNKNOWN; wholetransactiondurationnotinteredgegap.

ReadAGENTS,retainedcompletehistory/rereadlatestmemory,script,adapter,decoder,
tests andworkingtree. Extendedscripts/diagnose_runtime_i2c.py with explicit
--runtime-status flag selectingonly0x2B:0x1200/128/RT64; defaultstilloriginal
single0x2A:0x1180/16/RCAP. --executerequired,workeropensonlyselectedportonce,
no2Apreflight,statusaliasorwaveformcommands. SameOWNER_SERIALchannelB25kHz,
PyFtdi0.57.2,oneattempt/noautoretry,publicexchangeBEpointer/repeatedSTART/STOP.
One-shotworkerrejectssecondread/othertarget. Existingadapter/client/decoderunchanged.

Resultretainsfull128hex(orreturnedshortbytes),actualcount,workerexchange/parent/
totalmonotonicdurations. Existingstatusdecoderaddsstateinteger+name,pending,
transport_error,epoch,ready,fault,status_version. Validnot-readysnapshotisreadPASS,
notready-for-waveformclaim. RuntimeoutcomesSHORT_READ,FRAMING_ERROR,INVALID_STATUS
separatefromNACK,TIMEOUT,IO_ERROR,CLEANUP_ERROR;capabilityoutcomesunchanged.
No decodedfieldsinventedforbadframes. ExactwireACKphaseunsupportedbypublicAPI;
noelectricaltimingmeasurementorrootcauseinference. Boundedsingleworkercleanup
andnon-overwritingoutput/IN_PROGRESSpreserved. Noautomaticclear/reset/reconnect.

Extendedverification/transport/test_diagnostic.py: fullresponseincllastbyte,
decodedfields,ready0,invalidmagic/version/reserved/state,short/FF,NACK/timeout/hang,
2Bonlyaddress/pointer/count,oneattempt,replay/crosstargetrejection,CLI/JSONsave.
Actualregression176PASS12.71s (26diagnostictests including13newruntime +150existing).
No failingrun. AlltestsSIMULATEDmocks;nohardwarecontroller instantiated. CLIhelp
onlyrun. Logsreports/milestone6_4c5/{offline-tests.log,help.txt}. AST/gitdiffcheckPASS;
521publishedfilesunchanged,onlypriorC2Clientdiff,bitstreamhashunchanged,
C4physicalresultbytepreserved. NoRTLsim/synthesis/buildnecessaryorclaimedrerun.

Reportreports/milestone6_4c5_runtime_status_preparation.md. Exactowneronce-command:
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --runtime-status --output reports/milestone6_4c5/owner-runtime-status-01.json
Runtimeownerresultdoesnotyetexist; PHYSICAL RUNTIME STATUS TEST PENDING.
SaveJSON/traceback;donotloop/deleteoutputtoretry/issuewaveformcommandsafterPASS.
Knownstuckbus/uncertainownershipstopconditions. Nologicanalyzeravailable;hosttiming
cannotconfirmwatchdogorheldSDAdiagnosis. NoUSB/FTDIhardwareaccess,reset,programming,
RTL/firmware/constraints/bitstreamchanges,commitorpushinthispreparation.
Prioruncommittedwork/evidencepreserved;memory/reportremainlocal.

## 2026-12-01 — M6.4C.6 runtime timing/watchdog investigation

ReadAGENTS,retainedcompleteprojecthistory/rereadlatestmemory andinspectedcommand/
legacyI2C/core/top/mailbox,hostadapter/decoder/one-shotdiagnostic,frozenprotocol,
C1–C5reports andinstalledPyFtdi0.57.2sources. Existinguncommittedworkpreserved.
OwnerphysicalBnowavailable: reports/milestone6_4c5/owner-runtime-status-01.json,
128FF,FRAMING_ERROR,69171136ns=69.171136ms;SHA256
64338875384bcc192aa249ed81dd3df933619b33a6f251972ed738efc315fec7.
A remains16RCAPbytesPASS23915571ns,hash13f4a8647e641768db79308b817ba05b72ea664c75ada678dc5fea822c97ca2a.
SupersedesC5physicalstatuspending: physicalattemptFAILED,rootcauseUNCONFIRMED.
Programming/acquisitionprovenanceownerreported;rawJSONconsistencycheckedoffline.

Exactwatchdoganalysis:17bitcounter,resetonSCLrise/fall,START/STOPorIDLE;else
increments. SDAtransitionswhileSCLlowarenotactivity. START/STOPpriorityoverexpiry;
ordinarySCLedgecoincidentwitholdthresholdstillpermits timeoutbranch. Timeout
releasesSDA,stateIDLE,diagnostic2,clearswriting/counter,retainspointer/snapshot.
Pointer1200lowbyte->IDLE permitslongwaitbeforerepeatedSTART. Paramhazardconfirmed:
TIMEOUT1200000 alonecasts1199999to17bit20351,so~1.696msnot100ms;widenbothcounter/
comparisonforanyfuturelongertimeout. NoRTLchangeapplied.

Addedverification/runtime_timing/{timing_tb.sv,test_timing.py,test_trace.py}.
12schedulesPASSonIcarus90.43s andVerilator,allframe/diagnosticbytesidentical:
normal,1/9mspostreadACKPASS;11mspostACK128FFdiag2;11msbyte32tail96FF;
11msafterwriteaddress/pointerHINACK(expectedfatal/nonzeroexits,testasserted);
16mspointerLOwaitPASS;resetafterreadACK128FFdiag0;wrongpointer1400zero128diag3;
attemptSTOPgivesA5+127FFdiag0;1msper16bytechunkgapsPASS. Fullsecondreadrecovery
checks exceptwritephaseNACKcases terminateintentionally. NoactualCPUexecution;
realmailboxandbothunchangedtargets,RCAPfixture/MMIOREADY. TwoadditionalIcarus
bench-onlyvariantsPASS:1200000paramtruncation2msFF;asymmetricSCLshapereadPASS.
Nounexpectedtestfailure. Simulationlogs/derivedvariantsinreports/milestone6_4c6.

PyFtdiconfiguredefaultlatency16ms,ACK SEND_IMMEDIATE,perbyteUSBackwaits/chunked
read/STOPepilogueUSBpurge. Default16msdoesnotproveactive16msgap; totalwirelower
boundsA7.2ms/B47.52ms,hostexcess16.716/21.651msnotgaplocation. Sourcewarnslower
latencycanlosesdata;1mslatencyideaexaminedbutnotretained/recommended,nophysical
latencychange. NoRTLfixselected:state-lossafterACKleadingtestedhypothesiswith
watchdogplausible,butglobalresetalsoreproducesexact128FF. Electricaltiming,clock,
reset,loadedimageandcauseUNVERIFIED. CompareAhosthandling,Bwiderlongertimeout,
Cstate-awarewatchdog,Dexplicitrecoveryinreport;resourceestimatesnotP&Rclaims.

Preparedisolatedhost-stagetrace scripts/diagnose_runtime_trace.py. Existing
scripts/diagnose_runtime_i2c.py gainsdefault-offtrace_timingworkerargument only;
normalC4/C5CLIbehavior/25kHz/defaultlatencyunchanged. Publiclogginghandlerduring
oneexchange:bounded64whitelistedstagenames+monotonicns,full128hex/decodedstatus,
noarbitrarypayload/privateAPIoverrides,noextraI2C/scans/commands/retry/clear.
Loggersrestored. EventsareHOST_LOG_EVENTS_NOT_SCL_TIMING;loggingcanperturbOS
scheduling. Sameexplicitexecute/non-overwriteoutputandboundedworkercleanup.

Pythoninitial180PASS12.34s;final181PASS13.27s (176prior+5tracetests,including
spawnedmockworkerandJSONsave). CLI--helponlyran;nohardwarecommand. AST/diffcheck
PASS. 480task-startsource/evidencehashesallunchanged;521publishedentriesunchanged,
onlypriorC2Clientdiffamong522. Runtimebitstreamstill
 d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa.
BothphysicalJSONpreserved. NoFPGAprogramming/USBhardware/driver/jumperchange,
RTL/firmware/constraintsedit,synthesis/route,commitorpush. TestbenchVerilator
compilewarningsretained,notproductionlintsignoff.

Reportreports/milestone6_4c6_runtime_i2c_timing.md. Nextowneronce-onlydiagnostic,
knownidle/exclusivebus/samecandidate:
.venv/bin/python scripts/diagnose_runtime_trace.py --execute --output reports/milestone6_4c6/owner-status-trace-01.json
Noownertraceexistsyet. PreserveJSON/traceback;donotloop/reprogram/issuewaveform
commandsafterPASS. MaylocatehostwaitsaroundaddressACK/readchunks/epilogue;cannot
proveSCLgapsorrootcause. SuccessfulRT64diag2wouldindicatehistoricaltimeout,not
necessarilythisattempt. Noautomaticnineclockrecovery. Stopofflinependingownerdata.

## 2026-12-01 — M6.4C.7 isolated internal I²C diagnostic variant

OFFLINE VERIFIED diagnostic experiment; PHYSICAL TEST PENDING. Read instructions,
retained full history, reviewed original targets/core/top/map/decoders/constraints
and C2–C6 investigations. Owner's latest saved trace is 128 FF in 68.893458 ms;
it does not establish SCL gaps. Root cause remains unconfirmed after owner power
cycle/reprogramming. No waveform commands or hardware operations were performed
by Codex. Branch master remains 879ad5f0f80cb9830b9a7b913fe0f3a774473016.

Added fpga/lifcl40/runtime_diagnostic/{generate.py,build.py,README.md,
diagnostic_command_i2c.sv,diagnostic_core.sv,diagnostic_top.sv,
i2c_diagnostic_bank.sv}. Generated copies retain original controller body and add
observation-only ports/logic; original runtime files remain unchanged. Core mux
adds only unused 0x2A:1300–133F, ID27/version1/64-byte little-endian bank. Existing
capture/CP63/RCAP/metadata and 0x2B command/result protocols unchanged. Watchdog
still 120000 cycles; 12 MHz and pins unchanged. No production DSP/CPU change.

Ten saturating 16-bit counters/sticky bits: accepted 2B address, pointer low-byte
completion, owned START, read acceptance, status snapshot assignment, TX_PREP
per byte, eight-bit byte completion, actual watchdog branch, owned STOP, sampled
system-reset assertion. Saturating32-bit event-cycle count, last pointer/state,
last watchdog state/idle count. Reset sentinel15 instead of undefined pre-reset
state. Bank survives system rst, not configuration/power loss. Board top normally
resets only on startup; no electrical reset source inferred. Local waveform reset
not counted. Snapshot tracks live during constant first byte, freezes thereafter;
read entire64 from1300, require two matching snapshots. Saturation is explicit.
Watchdog can fire in partial address phase before target ownership; use fault
state/progress, not count alone, to associate a timeout with a status attempt.

Added scripts/read_internal_i2c_diagnostics.py: offline strict decoder plus explicit
--execute owner reader, only 0x2A1300 two64-byte exchange reads, BE pointer,
repeatedSTART/STOP, PyFtdi0.57.2 channelB OWNER_SERIAL 25kHz. Bounded C1 process lifecycle,
one read pair, no write/retry/clear/scan/reconnect/2B command. Exclusive new JSON
output, both full frames/durations/decoded counters/errors. Help/import inert.
No physical reader invocation occurred; mock origin SIMULATED.

Added verification/internal_i2c/{internal_tb.sv,test_internal.py,run_cross.py,
bank_tb.sv,test_bank.py,test_reader.py}. Six targeted Icarus cases PASS185.59s;
same six Verilator cases PASS, all status/diagnostic bytes identical. Normal128
RT64, watchdog11ms128FF, reset128FF, invalid1400pointer128zero, one-byte interruption,
two back-to-back status reads. Three64-byte diagnostic reads per case, complete
status against Python, original target cycle-by-cycle SDA/frame/diagnostic equality.
Actual mailbox/targets; bench MMIO marks ready, does not execute CPU firmware.
Watchdog records state7/119999 idle cycles; injected reset increments reset only
with sentinel15. Initial monitor sampled undefined startup pre-reset state and
failed Icarus decoding; initial progress log/explanation retained, sentinel fix
only in experimental monitor. Final results resolve that defect.

Two bank tests PASS on Icarus/Verilator10.70s: snapshot coherence, refresh, saturation,
reset edge count/retention, fault observation. Final Python200PASS12.75s =181existing
host/protocol/diagnostic regressions +19new reader tests, including mocks/one-pair
worker enforcement/cleanup and decoding all saved simulator frames. Earlier198
Python run and18-reader run also PASS. No full247 DSP baseline or CPU waveform
regression rerun claimed; earlier evidence preserved. Strict full-design Verilator
lint PASS with existing CPU waivers only.

Isolated build build/lifcl40/runtime_diagnostic: firmware rebuild equals original
4096-byte ROM; Yosys synthesis/check, nextpnr LIFCL-40-9BG400C routing/12MHz timing,
Project Oxide pack/unpack/repack, pins/open-drain/configuration-persistence audit PASS.
14014 OXIDE_COMB (+644 versus B2),7163 FF(+489),4EBR(unchanged),160RAMW(unchanged).
Estimated Fmax83.022003MHz, setup margin+71.288334ns. Named monitor488FF plus1owned
flag; partial mapped names107CCU2/44LUT4/4WIDEFN9, not complete logic attribution.
No extra memory or DSP multiplier. Experimental bitstream:
build/lifcl40/runtime_diagnostic/diagnostic.bit
SHA256 fe5b349d4776cb629e56105f4264b79b33eb84a7c3be66ef5bd585a2c33a84a5
DIAGNOSTIC BUILD — NOT PRODUCTION VERIFIED.
Original runtime.bit remains d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa.

Report reports/milestone6_4c7_internal_i2c_diagnostics.md; logs/results/audit and
preservation hashes under reports/milestone6_4c7/. Owner-only proposed procedure:
review audit/hash, deliberately load separate diagnostic SRAM image, read matching
ID27 before pair, one existing C5 RT64 attempt, after pair only after full response
and completed cleanup. Stop on NACK/timeout/short/malformed diagnostic/inconsistent
pair/cleanup failure; no automatic recovery. Exact commands in report. Counters
can distinguish observed internal mechanisms, cannot establish electrical root
cause or full event ordering. No request or execution of physical programming in
this task; no USB/FPGA access, constraints/driver/jumper change, commit or push.
Preserve earlier uncommitted C1–C6/visualization work; memory remains local/ignored.
Final integrity: 481 pinned source/build/evidence files unchanged, including all
three owner JSON records; 521/522 published inventory entries unchanged, with only
the known pre-existing C2 client edit. New Python AST checks and git diff --check
PASS. No tracked production edits or prior work discarded. Final reader CLI help
only exercised; artifact hashes saved for this experimental source/image set.

## 2026-12-02 — M6.4C.8 evidence review and M6.4C.9 watchdog experiment

M6.4C.9 OFFLINE VERIFIED; PHYSICAL RETEST PENDING. Read AGENTS and complete retained
project history, reread memory and reviewed runtime/legacy targets, C7 instrumented
sources/build, host transport, lease contract and C4/C5/C6/C8 physical records.
Existing uncommitted work preserved; master remains
879ad5f0f80cb9830b9a7b913fe0f3a774473016. No hardware/USB/I2C access, programming,
driver/jumper/constraint change, production DSP/CPU/firmware change, commit or push.

C8 owner evidence now supersedes C7's unconfirmed-watchdog status for that attempt.
reports/milestone6_4c7/owner-diag-before-01.json and owner-diag-after-01.json each
contain two matching64-byte ID27v1 frames. Offline decode matches saved fields.
Before watchdog0/reset1; after address2,pointer1,ownedSTART1,read1,snapshot1,
byte_start1,byte_complete0,watchdog1,reset1,faultTX7,idle119999. owner-status-01.json
is128FF,FRAMING_ERROR,69.666181ms. CONFIRMED internal expiry in TX before byte0
completed, no additional sampled reset. Acquisition/load provenance owner-reported.
Physical inactivity origin and electrical gap remain unmeasured; historical JSON
UNDETERMINED field preserved. Earlier C4/C5/C6 records also preserved unchanged.

Selected isolated policyB: finite uniform inactivity timeout with derived width,
experimental100ms=1200000 nominal12MHz clocks,21-bit counter/limit1199999.
Supported signed32-bit integer N=1..12000000 (up to1s), width=max(1,clog2(N)),
explicit bounded terminal cast; constant guard rejects others. Tiny values are
arithmetic test settings, not25kHz operating settings. Existing START/STOP priority,
SCLactivity reset, terminal-cycle expiry priority, SDA release/IDLE/diagnostic2/
unpublished partial-write behavior unchanged. No new states or disabled watchdog.
100ms is a test point that tolerates11/20/50ms pauses, not production qualification.
Original17-bit truncation hazard avoided. No new absolute transaction timer;
continuing activity can extend total duration, host deadlines remain bounded.

New fpga/lifcl40/runtime_watchdog/{generate.py,build.py,README.md,
watchdog_command_i2c.sv,watchdog_diagnostic_bank.sv,watchdog_core.sv,watchdog_top.sv}.
Generator reads C7 copies, writes only new variant. Original B2/C7 source/images
untouched. New ROM path rebuilt byte-identical; firmware/DSP/CSR/CPU reused.
ID27 address1300/64-byte layout/field offsets unchanged, explicit diagnostic
version2 permits full32-bit fault-idle field atoffset28h instead of17bits plus
reserved upper bits. This is diagnostic-format refinement only; runtime command,
capture and RT64 protocols unchanged. Bank reset retention/saturation unchanged.
New scripts/read_watchdog_diagnostics.py decodes v1/v2, retains v1 reserved checks;
original C7 reader remains unchanged/rejects v2. Explicit owner-only two-read bank
reader, bounded C1 worker, no retries/commands/scans/clear/reconnect/implicit USB.

New verification/watchdog/{watchdog_tb.sv,run.py,parameter_tb.sv,test_parameters.py,
test_watchdog_reader.py}. Eleven schedules PASS Icarus and Verilator, all full
status/ID27/RCAP lines identical: nominal;1ms chunk pauses;11/20/50ms afterreadACK;
110ms TX abandonment then recovery; repeatedSTART partialpointer; visibleSTOP;
back-to-back; alternating2A/2B; partialcommand then110ms RX timeout/no publication.
Timeout captures exact1199999 through0x2A, statesTX7/RX4, resetcountunchanged1.
Actualtargets/mailbox, bench MMIO-ready, no realCPUfirmware execution in these
focused tests. Full128byte status checks against independent expected Python
block and existing decoder; three diagnostic reads plusRCAP checks percase.

Parameter final6pytestPASS24.14s:10probes eachsim (1,2,3,7,8,17,131072,131073,
1200000,12000000), width/limit, expiry/IDLE/recovery and preserved terminal-edge
priority. Small values count naturally, large values seeded near boundary;
default100ms tested with actual110ms idle separately. Invalid-1/0/12000001/
2147483647 reject inIcarus. Initial bench failures retained in parameter-initial,
parameter-second,parameter-third: delta-cycle observation, enum assignment
compatibility, hierarchical SDA multi-driver override. Corrected bench uses real
START and no SDA override; no RTL alteration to force passing tests. Final
parameter-tests-fourth.log PASS, not overwriting earlier failure summaries.
Python220PASS13.30s:previous200 plus20new reader/version/evidence tests. Includes
mock-only worker framing/one-pair/no-write/cleanup, original C8 decode and allnew
simulation frames. No full247 DSP/CPU waveform/formal rerun claimed.

Full new FPGA build PASS: strictVerilator --Wall with existing CPU waivers only,
Yosys/check, nextpnr LIFCL-40-9BG400C routing/12MHz timing, Oxidepack/unpack/repack,
source/firmware/pin/open-drain/configuration-persistence audits. 13994COMB,
7175FF,4EBR,160RAMW. VersusC7:−20COMB,+12FF,0EBR; mappedmonitor496FF(+8),
commands2121FF(+4). Whole-design combinational optimization delta, not isolated
counter gate savings. EstimatedFmax81.572723389MHz,setupmargin+71.074333530ns.
PinsL13/F20/E20/E17/F13 unchanged; no extraDSP/PLL/clockdomain. Firmware3404bytes
in4096-byteROM equals baseline. Build path build/lifcl40/runtime_watchdog/watchdog.bit
SHA25621ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e
EXPERIMENTAL WATCHDOG BUILD — NOT PRODUCTION VERIFIED.
Original B2 hashd6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa
and C7 hashfe5b349d4776cb629e56105f4264b79b33eb84a7c3be66ef5bd585a2c33a84a5 unchanged.

Report reports/milestone6_4c9_watchdog_correction.md compares policiesA/B/C/D,
lease/recovery/resource tradeoffs, links exact experimental-rtl.diff, records all
results/failures and exact conditional owner procedure. Evidence/audit/diff/hash
manifests in reports/milestone6_4c9. Final524 pinned files unchanged;521/522
published entries unchanged, onlyknownpriorC2clientedit. NewPythonAST andgitdiff
--checkPASS. Reader --help only executed. Memory remains private/local.

Next owner step, after reviewing audit/hash: deliberately SRAM-load separate
watchdog.bit once, newreader initialID27v2 pair, oneexistingC5 --runtime-status
transaction, then newreader finalpair only ifstatusPASS/cleanup succeeded.
Expected watchdog0/reset1 and128bytescompleted; exactcommands inreport. Stop on
NACK/timeout/malformedresponse/inconsistentpair/cleanupfailure; save evidence,
no retries or waveform commands. Physical runtime root-cause origin,100ms policy
sufficiency, capture-download/lease performance and legacy stuckbus recovery
remain unqualified. 60slease unchanged and independent; no implicit renewal or
release. Stop offline here; do not begin waveform physical verification.

## M6.4C.11 — offline first runtime waveform preparation (2026-12-02)

Owner C10 evidence now reviewed: watchdog image SHA256
21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e,
RT64 IDLE/ready1/pending0/error0/fault0/epoch0,128bytes,69.742637ms;
ID27 consistentpairs watchdog0/reset1. Physical status PASS owner-provided,
no physical commands/captures performed by this task.

142byte starts/completions withlastpointer128D indicate extra controller TX
activity, not an arbitrary monitor offset. InstalledPyFtdi0.57.2 optimized
_do_read/read_data_bytes with mockedUSB payload0,34,48,46 reproduces requests
48+48+46=142 while returning128 and leaving14queued. ActualphysicalUSBtrace
notrecorded; precisephysicaloverqueue cause LIKELY, not independently measured.
Icarus142bytebench produces exact first128RT64,counters142,pointer128D,
watchdog0/reset1; finaleventstate differsIDLEvsphysicalNEXT dueSTOPtiming.
No RTL change. NonoptimizedPyFtdi profile requests97+31=128 in mocktest.

New scripts/run_physical_runtime.py: one500/1000/2000kHz toneperinvocation,
FTWs178956971/357913941/715827883,step0,length10000,repeat/outputenabled,
phasezero,1024samples. Ownernonzero64bitsession, durablefsyncjournal and
exactpendingframebeforewrite, session/seqpersist, OPEN0 thenCAPTURE/LOCK/RELEASE
1/2/3,4/5/6,7/8/9. CombinedCAPTURE firmwareoperation preservesatomicCOMMIT,
armbeforestart andcompletion. Exactmetadata/generation/epoch/appliedsettings,
previousACKandpriorcapturevalidation acrossinvocations. Two4112byterawreads
underlease, RELEASErequired, independentruntimecomparator andoriginchecking.
Failures BLOCKED, noreplay/reconnect/implicitSTOP/reset/release, eventrawbytes
preserved. Oneprocessjournalfilelock; unrelatedtools must remainclosed.
Runtime continuesaftercapture; captureleaseexpiry doesnotstopwaveform.

host/ft2232h_transport.py optionalread_optimization parameter; Nonepreserves
priorbehavior. NewworkflowexplicitFalse/publicconfigure(rdoptim=False),pins
PyFtdi0.57.2. Statusalias readwithoutpointer avoidsbusywriteNACK; optimized
extra clocks couldleavealiasrange andbreakpolling. 100msstatussuccess doesnot
provewrite/download timing. Profilephysicalqualification remains pending.

New verification/physical_runtime/: test_read_accounting.py,test_workflow.py,
overread_tb.sv,check_overread.py. Focused15PASS5.39s; realclient+realadapterworker
withmockPyFtdi, three1024sampleSIMULATED acquisitions exactPythoncomparison;
notnewRTLwaveformevidence. FailuresNACK,uncertainexecution,timeout,badconfig,
session,stalegeneration,expiredlock,interrupted/differentraw,numericalerror,
reset,wrongorder; cleanupandnoreplaychecked. Broader244PASS268.30s:100runtime
host/protocol plus transport,status/internalI2Ctests,watchdogreader andnewtests.
IncludesexistingIcarus andVerilatorbanktests. No247baselineorbuildrerunclaimed.
Firsttracehelperimportwrongdecode_bank correctedtoexistingdecode, checkPASS.

Report reports/milestone6_4c11_runtime_physical_preparation.md documentscommands,
limitations,recovery,wiresequence,evidence andexactownerprocedure. C11logs/audits
preserved. 596pre-taskpinnedfiles:594unchanged, intentionaladapterchange plus
UNINTENTIONALexistingtestoverwriteofC7bank-verilator.log. Originalgeneratedlog
bytesnotbackedup; originalhashretained, rerunlogcopiedtoC11. No fabricatedrestore.
Allphysicalevidence,B2savedresults,firmware,DSP/CPUandthreebitstreamsunchanged.
Futurelegacytestsrerunmustredirectlogs/backupthemfirst. NoUSB/FPGAaccess,hardware
programming,commit/push. Memorylocal/private. Nextownerstep: choosefreshsession,
runnew --execute workflow for500kHz only, reviewPASS/READY before separate1MHz
then2MHz. Stoponanyfailure; do notdeletejournalorbypassBLOCKEDstate.

## M6.4C.12 — explicit fresh-directory runtime continuation (2026-12-02)

Owner500kHz physical runtime capture now PASS inreports/milestone6_4c11/owner-run-01.
Fresh unchangedruntimecomparator recheck:1024samples,G1/C1,allI/Q/valid/start/end
mismatches0,alignment0,max/RMS0,rawdouble-readtrue. Ownerprogramming/acquisition
provenance separatefrom independentofflinecomparison. Journal session64110001,
READY,pendingnull,nextseq4,epoch1,generation1,lastACK RELEASE3. Eventframesonly
OPEN0/CAPTURE1/LOCK2/RELEASE3. Physical1MHz/2MHz notyetverified.

Failed1MHz usednewowner-run-02 withoutpreviousreference; originalscriptrequired
500kHz fornewroot, expectedlaterfrequenciesinsamesharedroot. Sourceguardprecedes
mkdir/journal/open/commands; adapterconstructioninert. owner-run-02 absent at
inspection; no deletion. This reportedexceptionpath didnotopenUSB orsendcommands.
OriginalC11sourcebackedup inC12workflow-before.py; rootcausehostworkflowcontract.

Modified scripts/run_physical_runtime.py: explicit --previous-run, freshoutput
requiredforallstages; validatesREADY/no pending/temp/schema/image/session/origin,
priorPASS/hash/CRC/raw/CSV/exactPython evidence,expectedsequence/epoch/generation,
configurationandACKs. SupportslegacyC11journal. Newjournallinkspreviousabsolute
path+SHA; previousfilesopenedreadonly. Ancestoradvisorylocksserializecooperating
chains. Continuationusesexisting session/noOPEN, nextseq4then7. Preflightlive
RT64 APPLIED/expectedepoch/ready/noerror/pending thenbyte-identicalpreviousRS64
RELEASE preventscommandsonstale/reset/session/configstate. Noautomaticreplay,
reconnect,STOP/RELEASE/reset; failednewrunBLOCKED,previousevidenceunchanged.

PreservedrealClient/transport/protocol/firmware unchanged. Oldmocktestadaptedto
freshdirectories; newverification/physical_runtime/test_continuation.py. Actual
workflow+Client+worker withmockPyFtdi:three1024sampleSIMULATEDcaptures exactPython,
G1/2/3,C1/4/7,epoch1/2/3,10framesseq0..9,oneOPEN,noreprogramming. Testscovermissing/
notPASSprevious,session/seq/epoch/gen/ACK/raw/image mismatch,unknownpending,temp,
reset/stalelivestate,USBdisconnect/statusfailure,existingoutput,uncertainexecution,
noreplay,ancestorlocks/hash changes. Priorwhole-directoryhashesunchanged.

Freshselectedregressions216PASS29.78s (100existinghost/protocol+transport/
diagnostics+40focused); earlier15PASS5.41s,38PASS15.76s retained. No failedruns.
NoRTLsim/build/247baseline rerunclaimed. Avoidedlegacytestswitholdlogwrites.
C12preservation664pins:662unchanged; onlyworkflowanditsoldmocktestintentionaledits.
Allphysicalevidence,C11reports,bitstreams,productionDSP/CPU/firmware preserved.
Nohardwareaccess/programming/commit/push. Existingunrelatedworkretained.

Report reports/milestone6_4c12_runtime_continuation.md supersedesC11same-root
continuationinstructions. Exactnextownercommand (NOTEXECUTED):
.venv/bin/python scripts/run_physical_runtime.py --execute --previous-run reports/milestone6_4c11/owner-run-01 --run-dir reports/milestone6_4c11/owner-run-02 --session 64110001 --frequency-khz 1000
OnlyafterPASS/READY usepreviousowner-run-02,freshowner-run-03,frequency2000.
Do notreflash/restartsession/deleteexistingoutput/bypassBLOCKEDancestor. Same
loadedwatchdogimage,exclusivebus,nointerveningreset/commands prerequisites.
Absolutejournalchainpathsmustremainavailable; noautomatedrelocation/recovery.
Physicalhigherfrequenciespending,100mswatchdoganddisconnection/lease limitsremain.

## M6.4C.13 — physical runtime visualization package (2026-12-02)

Owner now reports500kHz/1MHz/2MHz captures allphysicalPASS usingoneexperimental
100mswatchdogimage. Read instructions and retained complete prior memory plus
newhistory; inspected master879ad5f0f80cb9830b9a7b913fe0f3a774473016 and preserved
existinguncommittedwork. Nohardware/USB/FTDI/I2Caccess,commands,programming,
RTL/firmware/buildchanges,commit/push occurred.

Freshmandatoryvalidation ofreports/milestone6_4c11/owner-run-01/02/03:
all3PASS,HARDWARE_READBACK,1024complexsampleseach,3072total (6144scalarI/Q).
G1/2/3,C1/4/7,epoch1/2/3,session64110001,OPEN0once,commandsseq0..9.
JournalsREADY,no pending,linkedprevioushashes andlivepreflightACKsconsistent.
CAPTURE/APPLIED/LOCK/RELEASE identities,CRC,h sa256manifests,rawdouble-read,
rawCSV,allreturnedeventresponses checked. IndependentNumPy RFC1integerunpack
agreeswithestablishedparser. Fresh independentChirpModel/nco_lut/nco references
exactallfivefields; everyI/Q/valid/start/end mismatch0,records0,alignment0,
max/RMSI/Q0. Flagcounts1024valid,one startat0,noendperprefix. Nooffsetsearch,
normalization,smoothing,syntheticmeasurementorRTL-LUTreference.

AppliedFTWs178956971/357913941/715827883;step0,length10000,repeat/outputON,
phasezero,14bitIQ/32bitphase. CalculatednominalHz500000.0009313226,
999999.9990686774,2000000.0009313226. Nominal12MHzclocknotindependentlycalibrated;
index1023time85.25us,1024slots85.333us. Full10000samplewaveformsnotcaptured.
SameimageSHA21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e
recordedprofiles/journals. No-reflashisownerreported,supportedbycontinuitybut
notauthenticatedloadedimage/progammeraudit. LocalwaveformepochsarenotFPGAreset
counts. Noacquisitiontimestampssaved; timelineusesorderedcommandsandexplicitly
labeledjournalfilesystemmtimeUTC,notelapsed/acquisitiontime.

Createdanalysis/plot_physical_runtime.py; reports/milestone6_4c13/visualizations/
README.md,verification_summary.json,andsevenPNG:
fig01_physical_runtime_frequencies.png;fig02_hardware_vs_python.png;
fig03_iq_constellations.png;fig04_numerical_error.png;
fig05_runtime_configuration_timeline.png;fig06_engineering_summary.png;
fig07_linkedin_fpga_runtime.png. All2400x1350. Consistentteal/blue/orangetones;
fig1samples0–95,fig2/6/7samples0–47 overlays; constellationall1024plusderived
atan2phaseview,errorsall1024. Noanalogmodulation/spectral/RFclaim. Darksummary
andLinkedInarchitecturegraphics includeexperimentalwatchdog/provenance.

PlotterrunsPASS; firstLinkedInheadlineoverlapfixed, legendsmovedoutsidewaveform
regions. Everyfigurevisuallyinspected, changedlayoutsreinspected; PNGintegrity,
dimensionsandhashesPASS. Existing100host/protocoltestsPASS0.33s. PythonASTand
gitdiff--checkPASS. NoRTLsim/synthesisrerunclaimed.770pre-existingpinnedfiles
allunchanged,includingphysicaldata,journals,previousimages,DSP/CPU/firmware and
bitstreams. Noexistinglogoverwritten. JSONincludesperrun/aggregatecomputedstats,
exactrationalfrequencies,input/outputhashes,sourcepaths andlimitations.
Tasklogs/preservationauditsinreports/milestone6_4c13. Stopaftervisualization;
nextownerstepreviewpublicationgraphics, noadditionalhardwareworkauthorized.

## 2026-12-03 — Milestone 6.4C release preparation and publication checks

Physical runtime digital FPGA verification is complete for 500 kHz -> 1 MHz ->
2 MHz: 1024 samples each, 3072 complex / 6144 component values; generation1/2/3,
configID1/4/7; every I/Q/valid/start/end mismatch, alignment, maximum/RMS error0.
Independent recomputation and original hashes PASS. VexRiscv/Wishbone runtime
control, phase-zero local restarts, same-image continuity owner-reported and
consistent with private session/ACK evidence, not cryptographic device identity
or continuous programming audit. Experimental100ms watchdog image SHA remains
21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e.

Publication adds rootREADME architecture/table/gallery,
reports/milestone6_4c13_physical_runtime_release.md, seven unchanged2400x1350
PNG images plus optional1672x941 conceptual poster, originalverification_summary,
C1–C13 software/diagnostic/watchdog sources/tests/reports, and byte-identical public
raw/CSV/ACK/metadata captures under examples/physical_runtime. Original operational
journals/USB identifiers remain local. Public numeric comparison works from a
fresh clone; full plotter/continuity audit still requires retained private journals.

Publication-only changes: explicit OPENRF_FTDI_URL instead of embedded USBserial;
mock-image fixture for isolated softwaretests; compact extracted simulation and
response-only C8 fixtures; documentation privacy placeholders. Original reports
and full memory backed up in ignored reports/milestone6_4c_release/private.
Current user's explicit request to publish PROJECT_MEMORY supersedes previous
private-memory convention; all engineering history retained, personal path/serial
redacted. AGENTS stays private. No production RTL, CPU, firmware or model changes.

Fresh tests:255PASS30.54s locally and255PASS30.64s inpublic-onlyexport; two additional
URLselection/inertimporttestsPASS. Originalphysicalhashes and44publishedprotected
source/evidencefiles unchanged, originalB2/C7/C9bitstreams unchanged, seven C9
FPGA source/build hashes match recorded audit. C9 lint/synthesis/routing/packing
results historicalPASS:13994COMB7175FF4EBR,81.572723MHz,+71.074334ns@12MHz; no
build or full247baseline rerunclaimed. AllsevenmandatoryPNGverifiedvisuallyand
byhash/size; optionalposterillustrativeonly. Noimage regeneration orhardwareaccess.

One normal master commit/push is authorized after final staged/export audits.
Publication commit SHA is resolved from Git history rather than embedded in its
own content (self-referential SHA is impossible). The post-push receipt is saved
locally at reports/milestone6_4c_release/publication_receipt.json and reported to
the owner; this precommit entry does not falsely claim a push has already happened.
No tags/releases/branches/history rewrite. Remaining limits: nominalclock,1024
sampleprefixes,experimentalwatchdog,noanalogRF/SFDR/phasenoise/fullchirpsweep.
Next planned milestone6.5 RuntimeFMCWChirpVerification; not started.

Final public-only export suite including URL tests:257PASS30.54s. Three public
datasets independently verifiedPASS inisolatedexport,3072complexsamples0errors.
All stagedblobs matchedreviewedfiles; publication inventory excludesitself.
