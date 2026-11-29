#include "openrf.h"
typedef unsigned int u32;
static volatile u32 *const m=(volatile u32 *)0x40020000u;
static volatile u32 *const c=(volatile u32 *)OPENRF_BASE;
static u32 req[16], last[16], cache[32], applied[8];
static u32 session_lo,session_hi,last_seq,have_last;
#define R(o) c[(o)/4]
#define M(o) m[(o)/4]
static u32 crc(const u32 *p,u32 bytes) {
    u32 v=~0u;
    for(u32 j=0;j<bytes;j++) {
        v ^= (p[j>>2]>>((j&3)*8))&255;
        #pragma clang loop unroll(full)
        for(u32 k=0;k<8;k++) v=(v>>1)^(0xedb88320u & (0u-(v&1)));
    }
    return ~v;
}
static u32 any(u32 a,u32 b) {u32 v=0;for(u32 i=a;i<b;i++)v|=req[i];return v;}
static u32 fault(void) {return M(0x11c)|*(volatile u32 *)0x40010004u;}
static u32 reset_wave(void) {
    M(0x110)=1;
    for(u32 j=0;j<8;j++)applied[j]=0;
    for(u32 i=0;i<4096;i++) {
        if(!M(0x114)) {
            if(R(ADDR_STATUS)||R(ADDR_CONFIG_SEQUENCE))return 9;
            return 0;
        }
    }
    return 10;
}
static u32 apply(void) {
    if(R(ADDR_STATUS)&STATUS_BUSY)return 8;
    if(R(ADDR_ERROR_STATUS))return 9;
    u32 vals[9]={1,0,0,req[8],0,req[9],(req[9]&0x80000000u)?~0u:0,req[10],req[11]};
    /* MODE then all contiguous waveform shadows, skipping immediate RUN_CONTROL. */
    R(ADDR_MODE)=1;
    for(u32 i=1;i<9;i++) c[(ADDR_NCO_PHASE_INC_LO/4)+i-1]=vals[i];
    if(R(ADDR_MODE)!=1)return 9;
    for(u32 i=1;i<9;i++)if(c[(ADDR_NCO_PHASE_INC_LO/4)+i-1]!=vals[i])return 9;
    u32 old=R(ADDR_CONFIG_SEQUENCE);
    R(ADDR_COMMAND)=CMD_COMMIT;
    if(R(ADDR_CONFIG_SEQUENCE)!=old+1 || (R(ADDR_STATUS)&(STATUS_CONFIG_VALID|STATUS_CONFIG_DIRTY))!=STATUS_CONFIG_VALID || R(ADDR_ERROR_STATUS))return 9;
    R(ADDR_RUN_CONTROL)=req[12];
    if(R(ADDR_RUN_CONTROL)!=req[12])return 9;
    for(u32 i=0;i<8;i++)applied[i]=req[6+i];
    return 0;
}
static u32 start(void) {
    u32 s=R(ADDR_STATUS);
    if(s&STATUS_BUSY)return 8;
    if((s&(STATUS_CONFIG_VALID|STATUS_CONFIG_DIRTY|STATUS_RUN_ENABLE))!=(STATUS_CONFIG_VALID|STATUS_RUN_ENABLE))return 12;
    if(R(ADDR_ERROR_STATUS))return 9;
    if(!M(0x124) && applied[4]<1024)return 12;
    R(ADDR_COMMAND)=CMD_CLEAR_STATUS;
    R(ADDR_COMMAND)=CMD_START;
    for(u32 i=0;i<4096;i++) {
        if(R(ADDR_ERROR_STATUS))return 9;
        if(R(ADDR_STATUS)&(STATUS_BUSY|STATUS_DONE_STICKY))return 0;
    }
    return 10;
}
static u32 action(u32 a) {M(0x220)=a;return M(0x224);}
static u32 capture(void) {
    u32 e=action(1);
    if(e)return e;
    e=reset_wave();
    if(!e)e=apply();
    if(!e){M(0x234)=req[4];e=action(3);}
    if(!e)e=start();
    if(e){action(7);return e;}
    u32 n;
    for(n=0;n<4096;n++) {
        if(M(0x208))return M(0x208)==2?10:17;
        if(M(0x200)==4)break;
    }
    if(n==4096){action(7);return 10;}
    if(M(0x218)!=1024){action(7);return 17;}
    u32 meta[32];for(u32 i=0;i<32;i++)meta[i]=0;
    meta[0]=0x34364352;meta[1]=1;meta[2]=M(0x204);meta[3]=req[4];
    meta[4]=session_lo;meta[5]=session_hi;meta[6]=M(0x118);
    meta[7]=R(ADDR_CONFIG_SEQUENCE);meta[9]=M(0x218);meta[10]=3;
    for(u32 i=0;i<8;i++)meta[12+i]=applied[i];
    meta[20]=*(volatile u32 *)MAILBOX_BASE;meta[21]=14;meta[22]=32;meta[23]=12000000;
    meta[31]=crc(meta,124);
    for(u32 i=0;i<32;i++)m[0x280/4+i]=meta[i];
    return action(2);
}
static void reply(u32 error,u32 state,u32 remember) {
    u32 r[32];for(u32 i=0;i<32;i++)r[i]=0;
    r[0]=0x34365352;r[1]=1;r[2]=req[2];r[3]=req[3];r[4]=req[4];r[5]=req[5]&65535;
    r[6]=state;r[7]=error;
    if(!M(0x114)){r[8]=R(ADDR_STATUS);r[9]=R(ADDR_ERROR_STATUS);r[10]=R(ADDR_CONFIG_SEQUENCE);}
    r[11]=M(0x118);
    for(u32 i=0;i<8;i++)r[12+i]=applied[i];
    r[31]=crc(r,124);
    for(u32 i=0;i<32;i++){m[32+i]=r[i];if(remember)cache[i]=r[i];}
    if(remember){for(u32 i=0;i<16;i++)last[i]=req[i];last_seq=req[4];have_last=1;}
    M(0x108)=state;
}
int main(void) {
    if(R(ADDR_IP_ID)!=IP_ID_VALUE || R(ADDR_ABI_VERSION)!=ABI_VERSION_VALUE || R(ADDR_CAPABILITIES)!=0x39) {
        *(volatile u32 *)MAILBOX_BASE=0xdead0001;
        /* Keep servicing malformed/fault status rather than claim readiness. */
    } else {M(0x10c)=1;*(volatile u32 *)MAILBOX_BASE=0x600d600d;}
    for(;;) {
        if(!M(0x100))continue;
        for(u32 i=0;i<16;i++)req[i]=m[i];
        u32 e=0,op=req[5]&65535;
        if(req[0]!=0x3436524f || req[1]!=0x00400001 || req[5]>>16 || req[14])e=1;
        else if(crc(req,60)!=req[15])e=2;
        else if(!(req[2]|req[3]))e=3;
        if(e){reply(e,5,0);continue;}
        if(op==1 && !session_lo && !session_hi && !req[4] && !any(6,14)) {session_lo=req[2];session_hi=req[3];}
        if(req[2]!=session_lo || req[3]!=session_hi){reply(3,5,0);continue;}
        if(have_last && req[4]==last_seq) {
            u32 diff=0;for(u32 i=0;i<16;i++)diff|=req[i]^last[i];
            if(diff){reply(5,5,0);continue;}
            for(u32 i=0;i<32;i++)m[32+i]=cache[i];
            M(0x108)=cache[6];continue;
        }
        if(have_last && req[4]<last_seq){reply(4,5,0);continue;}
        if((op==1 && req[4]) || (op!=1 && !req[4]))e=4;
        else if(op<1 || op>11)e=6;
        else if(op==2 || op==6 || op==8) {
            if(req[6]!=1 || req[7] || !req[10] || req[11]>1 || req[12]>1 || req[13] || ((op==6 || op==8) && !req[12]) || (op==8 && req[10]<1024))e=7;
        } else if(op==9 || op==10) {if(!req[6] || !req[7] || any(op==9?8:9,14) || (op==10 && !req[8]))e=7;}
        else if(op==4) {if(req[6]>1 || any(7,14))e=7;}
        else if(any(6,14))e=7;
        if(!e && fault())e=11;
        if(!e && op!=1 && op!=11 && M(0x120))e=13;
        if(!e && op==2 && (R(ADDR_STATUS)&STATUS_BUSY))e=8;
        if(!e && op==6 && !M(0x124) && req[10]<1024)e=12;
        if(!e && (op==8 || op==11) && M(0x20c)==1)e=14;
        if(e){reply(e,5,1);continue;}
        M(0x104)=2;M(0x104)=3;
        if(op==5 || op==6)e=reset_wave();
        if(!e && (op==2 || op==6))e=apply();
        if(!e && (op==3 || op==6))e=start();
        if(!e && op==4){R(ADDR_RUN_CONTROL)=req[6];if(R(ADDR_RUN_CONTROL)!=req[6])e=9;else if(applied[0])applied[6]=req[6];}
        if(!e && op==7)R(ADDR_COMMAND)=CMD_CLEAR_STATUS;
        if(!e && op==8)e=capture();
        if(!e && (op==9 || op==10)){
            M(0x228)=req[6];M(0x22c)=req[7];M(0x230)=op==9?req[4]:req[8];
            e=action(op==9?5:6);
        }
        if(!e && op==11)e=action(4);
        if(!e && fault())e=11;
        reply(e,e?((e==14 || e==15 || e==16 || (op>=9 && e==12))?5:6):4,1);
    }
}
