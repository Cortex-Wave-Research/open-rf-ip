"""Installed PyFtdi code, synthetic USB packets only. No device is opened."""
from collections import deque
from pyftdi.i2c import I2cController
from pyftdi.ftdi import Ftdi

def reproduce(optimized):
    c=I2cController();f=c._ftdi
    c._fake_tristate=True;c._ck_delay=10;c._tx_size=c._rx_size=4096
    c._read_optim=optimized
    f._max_packet_size=512;f._readbuffer=bytearray();f._readoffset=0;f._latency_threshold=0
    queue=deque();counts=[];index=0;usb_calls=0
    payload=b'RT64'+bytes(range(4,128))
    def write(cmd):
        nonlocal index
        # All generated commands are 3-byte read/write-bit/SET_BITS instructions,
        # except the final one-byte SEND_IMMEDIATE.
        pos=0;count=0
        while pos<len(cmd):
            op=cmd[pos]
            if op==Ftdi.SEND_IMMEDIATE:pos+=1;continue
            assert op in (Ftdi.SET_BITS_LOW,Ftdi.READ_BYTES_PVE_MSB,Ftdi.WRITE_BITS_NVE_MSB)
            if op==Ftdi.READ_BYTES_PVE_MSB:
                assert cmd[pos+1:pos+3]==b'\0\0'
                queue.append(payload[index%128]);index+=1;count+=1
            pos+=3
        counts.append(count)
        return len(cmd)
    def read():
        nonlocal usb_calls
        usb_calls+=1
        # Empty FIFO report starts the pipeline. Later reports deliberately
        # deliver 34,48,46 bytes, while previous requests still have data queued.
        if optimized:n={1:0,2:34,3:48,4:46}.get(usb_calls,len(queue))
        else:n=len(queue)
        assert n<=len(queue)
        return bytes([0x32,0x60])+bytes(queue.popleft() for _ in range(n))
    f._read=read;f.write_data=write
    c._i2c_write_data=write;c._i2c_read_data_bytes=f.read_data_bytes
    raw=c._do_read(128)
    assert raw==payload
    return counts,len(queue)

def test_optimized_overqueue():
    assert reproduce(True)==([48,48,46],14)

def test_exact_length_profile():
    counts,pending=reproduce(False)
    assert counts==[97,31] and sum(counts)==128 and pending==0
