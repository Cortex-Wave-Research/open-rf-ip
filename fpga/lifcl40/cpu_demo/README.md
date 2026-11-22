# LIFCL-40-EVN CPU compact chirp demo

Build from the repository root with:

```sh
bash fpga/lifcl40/cpu_demo/build.sh
```

The output is `build/lifcl40/cpu_demo/cpu_demo.bit`. The command builds and
audits the autonomous RV32I firmware first, then runs lint, synthesis,
place-and-route, bitstream pack/unpack/repack and image/hash audits. It never
programs hardware.

## Owner-supervised SRAM programming

With board power disconnected, verify JP2 installed and JP1 open for the native
12 MHz clock. Restore normal board power and USB, then load SRAM using the
board's FTDI serial number in place of `BOARD_SERIAL`:

```sh
openFPGALoader -b crosslinknx_evn --ftdi-serial BOARD_SERIAL \
  --write-sram build/lifcl40/cpu_demo/cpu_demo.bit
```

Expected after firmware setup: D3 on means CPU setup passed; D4 on means
nonzero waveform data or a chirp boundary was observed. A firmware or bus error
also lights D4 and leaves D3 off. This image uses a synchronous startup reset
sequencer initialized during FPGA configuration; it has no external reset
button input.

These are expected observations only. Milestone 6.3A did not program or
physically validate the image. SRAM configuration is temporary and is lost on
power-off.
