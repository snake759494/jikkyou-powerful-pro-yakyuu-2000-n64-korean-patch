"""대사 출력 라이브러리(상주 자리: idle 스레드 스택의 안 쓰는 아래쪽 0x8003aab0~0x8003cc00, 부팅 때 한 번 실음)"""
import keystone
BASE=0x8003aab0; LIM=0x8003cc00
HG=0x700   # 글꼴에서 반각이 시작하는 글자 번호
ks=keystone.Ks(keystone.KS_ARCH_MIPS,keystone.KS_MODE_MIPS32|keystone.KS_MODE_BIG_ENDIAN)
def asm(src,at):
    import re
    src=re.sub(r'#.*','',src); src=re.sub(r'\bjal (?=[A-Za-z_])','bal ',src)  # keystone은 jal 라벨을 gp 간접 호출로 바꿔 버린다
    L=['.set noreorder','.set noat']
    b,_=ks.asm('\n'.join(L)+'\n'+src,at); b=bytes(b)
    import capstone
    for i in capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32|capstone.CS_MODE_BIG_ENDIAN).disasm(b,at): assert '$gp' not in i.op_str,(hex(i.address),i.mnemonic,i.op_str)
    return b
def hi(a): return (a+0x8000)>>16&0xffff
def lo(a): x=a&0xffff; return x-65536 if x&0x8000 else x
def body(k,V):
    """k='D'(석세스) 또는 'E'(페넌트)"""
    """k='D'(석세스, 오버레이 10) 또는 'E'(드라마틱 페넌트, 오버레이 13). 구조체는 D가 4바이트 뒤로 밀림"""
    D=True; S=k=='D'; q=4 if S else 0
    o=dict(P=0xa0+q,C=0xa4+q,X=0xa6+q,Y=0xa8+q); LG=0xae+q; LX=0xb0+q; LY=0xb2+q; TY=0x14 if S else 0x12
    PTR,LOGW,BLK,CNT,GETC,RET=(0x80262730,0x80262724,0x80255b68,0x80262718,0x8023de74,0x8023e3dc) if S else (0x8023ad30,0x8023ad2c,0x80234e7c,0x8023ad24,0x802120b8,0x8021279c)
    G=V['G']  # 상태: +0 LAST(h) +2 PEND(h) +4 SP(b) +5 START(b) +8 용어 해설용 같은 묶음
    L=lambda n:'%s_%s'%(k,n)
    adv_bl=lambda x,y,wrap:f'''
 addiu $t0,$t0,0
'''
    s=f'''
{L('main')}:
 addiu $sp,$sp,-0x40
 sw $ra,0x3c($sp)
 sw $s3,0x38($sp)
 sw $s4,0x34($sp)
 sw $s5,0x30($sp)
 sw $s6,0x2c($sp)
 sw $s7,0x28($sp)
 sw $s0,0x24($sp)
 sw $s1,0x20($sp)
 sw $s2,0x1c($sp)
 lui $s4,{hi(G)}
 addiu $s4,$s4,{lo(G)}
'''
    if D: s+=f'''
 {'move $s5,$t0' if S else 'lw $s5,0x68($sp)'}
 {'nop' if S else 'lh $s1,0xa0($sp)'}
 {'nop' if S else 'lw $s2,0xa8($sp)'}
 lui $s0,{hi(PTR)}
 lw $s0,{lo(PTR)}($s0)
 sll $s1,$s1,1
 # 용어 해설 창(종류 0xb)은 상태를 따로 씀: 본문의 마지막 글자(조사 고르기)를 덮지 않게
 lh $t0,{TY}($s0)
 ori $t1,$zero,0xb
 bne $t0,$t1,{L('g0')}
 nop
 addiu $s4,$s4,8
{L('g0')}:
'''
    else: s+=f'''
 move $s2,$s0
 move $s0,$a0
 lw $s5,0x3d8($s0)
 lh $s1,0x3dc($s0)
 sll $s1,$s1,1
'''
    s+=f'''
{L('fetch')}:
 andi $s3,$s2,0x7f
 bnez $s3,{L('get')}
 lhu $v0,2($s4)
 beqz $v0,{L('get')}
 nop
 b {L('have')}
 sh $zero,2($s4)
{L('get')}:
 jal {L('getc')}
 nop
{L('have')}:
 ori $v1,$zero,0xffff
 beq $v0,$v1,{L('end')}
 ori $v1,$zero,0x4000
 beq $v0,$v1,{L('nl')}
 andi $s6,$v0,0xfff
 bnez $s3,{L('noadv')}
 addiu $t0,$s6,-0x13b
 sltiu $t0,$t0,10
 beqz $t0,{L('c1')}
 addiu $t0,$s6,-0x901
 addiu $s6,$s6,0x780
{L('c1')}:
 sltiu $t0,$t0,7
 beqz $t0,{L('c2')}
 addiu $t0,$s6,-0x908
 jal josa
 move $a0,$s6
 beqz $v0,{L('fetch')}
 move $s6,$v0
 b {L('c3')}
 nop
{L('c2')}:
 sltiu $t0,$t0,4
 beqz $t0,{L('c3')}
 sll $t0,$s6,1
 lui $v0,{hi(V['PT']-0x908*2)}
 addu $v0,$v0,$t0
 lhu $s6,{lo(V['PT']-0x908*2)}($v0)
 ori $t0,$zero,0x800
 sh $t0,2($s4)
{L('c3')}:
 ori $t0,$zero,{V['SP']}
 bne $s6,$t0,{L('c4')}
 lbu $t0,5($s4)
 ori $s6,$zero,0x800
{L('c4')}:
 beqz $t0,{L('c5')}
 sb $zero,5($s4)
 # 새 조각의 첫 글자: 문장부호 뒤면 한 칸
 lhu $t1,0($s4)
 lh $t2,{o['X']}($s0)
 beqz $t2,{L('c5')}
 andi $t2,$s6,0x7ff
 beqz $t2,{L('c5')}
 andi $t2,$s6,0x800
 bnez $t2,{L('c5')}
 ori $t3,$zero,{V['.']}
 beq $t1,$t3,{L('as')}
 ori $t3,$zero,{V['!']}
 beq $t1,$t3,{L('as')}
 ori $t3,$zero,{V['?']}
 bne $t1,$t3,{L('c5')}
 nop
{L('as')}:
 sh $s6,2($s4)
 ori $s6,$zero,0x800
{L('c5')}:
 andi $t0,$s6,0x7ff
 bnez $t0,{L('ink')}
 lh $t1,{o['X']}($s0)
'''
    if D: s+=f'''
 lh $t0,{TY}($s0)
 ori $t2,$zero,0xb
 bne $t0,$t2,{L('c6')}
 nop
 lh $t1,{LX}($s0)
{L('c6')}:
'''
    s+=f'''
 ori $t0,$zero,1
 sb $t0,4($s4)
 sh $zero,0($s4)
 andi $t0,$s6,0x800
 beqz $t0,{L('bl')}
 ori $s7,$zero,2
 beqz $t1,{L('fetch')}
 ori $s7,$zero,1
{L('bl')}:
 b {L('put')}
 nop
{L('ink')}:
 andi $t0,$s6,0x800
 ori $s7,$zero,2
 beqz $t0,{L('i1')}
 lbu $t0,4($s4)
 ori $s7,$zero,1
{L('i1')}:
 beqz $t0,{L('put0')}
 sb $zero,4($s4)
 jal {L('meas')}
 nop
 slt $t0,$s1,$v0
 bnez $t0,{L('put0')}
 nop
 b {L('put1')}
 move $s7,$v0
{L('put0')}:
{L('put1')}:
 # 닫는 괄호류가 아니면 마지막 글자로 기억
 lui $t0,{hi(V['CL'])}
 addiu $t0,$t0,{lo(V['CL'])}
{L('cl')}:
 lhu $t1,0($t0)
 beqz $t1,{L('cl2')}
 addiu $t0,$t0,2
 bne $t1,$s6,{L('cl')}
 nop
 b {L('put')}
 nop
{L('cl2')}:
 sh $s6,0($s4)
{L('put')}:
 ori $t9,$zero,2
 andi $t0,$s6,0x800
 beqz $t0,{L('w')}
 nop
 ori $t9,$zero,1
{L('w')}:
'''
    if D: s+=f'''
 lh $t0,{TY}($s0)
 ori $t1,$zero,0xb
 beq $t0,$t1,{L('blog')}
 nop
'''
    s+=f'''
 lh $a1,{o['X']}($s0)
 addu $t0,$a1,$s7
 slt $t0,$s1,$t0
 beqz $t0,{L('m1')}
 lhu $a2,{o['Y']}($s0)
 beqz $a1,{L('m1')}
 nop
 move $a1,$zero
 addiu $a2,$a2,1
{L('m1')}:
 addu $t0,$a1,$t9
 sh $t0,{o['X']}($s0)
 sh $a2,{o['Y']}($s0)
 slt $t1,$t0,$s1
 bnez $t1,{L('m2')}
 nop
 sh $zero,{o['X']}($s0)
 addiu $t0,$a2,1
 sh $t0,{o['Y']}($s0)
{L('m2')}:
 jal {L('draw')}
 move $a0,$s5
'''
    if D: s+=f'''
{L('blog')}:
 {'ori $s1,$zero,0x20' if S else 'nop'}
 lh $t0,{LG}($s0)
 beqz $t0,{L('ok')}
 lh $a1,{LX}($s0)
 addu $t0,$a1,$s7
 slt $t0,$s1,$t0
 beqz $t0,{L('b1')}
 lh $a2,{LY}($s0)
 beqz $a1,{L('b1')}
 nop
 sh $zero,{LX}($s0)
 jal {L('binc')}
 move $a1,$zero
{L('b1')}:
 bnez $a1,{L('b2')}
 andi $t0,$s6,0xfff
 ori $t1,$zero,0x800
 beq $t0,$t1,{L('ok')}
 nop
 lui $a0,{hi(LOGW)}
 lw $a0,{lo(LOGW)}($a0)
 lui $a3,{hi(BLK)}
 jal 0x8000539c
 addiu $a3,$a3,{lo(BLK)}
 lh $a2,{LY}($s0)
 lui $a0,{hi(LOGW)}
 lw $a0,{lo(LOGW)}($a0)
 addiu $a2,$a2,1
 lui $a3,{hi(BLK)}
 move $a1,$zero
 jal 0x8000539c
 addiu $a3,$a3,{lo(BLK)}
 move $a1,$zero
{L('b2')}:
 lh $a2,{LY}($s0)
 lui $a0,{hi(LOGW)}
 lw $a0,{lo(LOGW)}($a0)
 ori $t9,$zero,2
 andi $t0,$s6,0x800
 beqz $t0,{L('b3')}
 nop
 ori $t9,$zero,1
{L('b3')}:
 addu $t0,$a1,$t9
 slt $t1,$t0,$s1
 bnez $t1,{L('b4')}
 sh $t0,{LX}($s0)
 sh $zero,{LX}($s0)
 sw $a2,0x18($sp)
 jal {L('binc')}
 nop
 lw $a2,0x18($sp)
{L('b4')}:
 jal {L('drawb')}
 nop
'''
    s+=f'''
 b {L('ok')}
 nop
{L('noadv')}:
'''
    if D: s+=f'''
 lh $t0,{TY}($s0)
 ori $t1,$zero,0xb
 beq $t0,$t1,{L('ok')}
 nop
'''
    s+=f'''
 lh $a1,{o['X']}($s0)
 lh $a2,{o['Y']}($s0)
 jal {L('draw')}
 move $a0,$s5
 b {L('ok')}
 nop
{L('nl')}:
 ori $t0,$zero,1
 sb $t0,4($s4)
 sb $zero,5($s4)
 sh $zero,0($s4)
'''
    if D: s+=f'''
 lh $t0,{TY}($s0)
 ori $t1,$zero,0xb
 beq $t0,$t1,{L('n1')}
 nop
'''
    s+=f'''
 lh $t0,{o['X']}($s0)
 beqz $t0,{L('n1')}
 lhu $t1,{o['Y']}($s0)
 sh $zero,{o['X']}($s0)
 addiu $t1,$t1,1
 sh $t1,{o['Y']}($s0)
{L('n1')}:
'''
    if D: s+=f'''
 lh $t0,{LG}($s0)
 beqz $t0,{L('ok')}
 lh $t0,{LX}($s0)
 beqz $t0,{L('ok')}
 lh $a2,{LY}($s0)
 jal {L('binc')}
 sh $zero,{LX}($s0)
'''
    else: s+=f'''
 lh $t0,0x3d2($s0)
 beqz $t0,{L('ok')}
 lh $t0,0x3d4($s0)
 beqz $t0,{L('ok')}
 lhu $t1,0x3d6($s0)
 sh $zero,0x3d4($s0)
 addiu $t1,$t1,1
 sh $t1,0x3d6($s0)
'''
    s+=f'''
{L('ok')}:
'''
    if not D: s+=f'''
 lhu $t0,2($s4)
 bnez $t0,{L('ok2')}
 lw $v0,0x3c4($s0)
 lhu $t0,0($v0)
 ori $t1,$zero,0xffff
 beq $t0,$t1,{L('end')}
 nop
{L('ok2')}:
'''
    s+=f'''
 b {L('ret')}
 move $v0,$zero
{L('end')}:
 bnez $s3,{L('e1')}
 ori $t0,$zero,1
 sb $t0,5($s4)
 sb $t0,4($s4)
{L('e1')}:
'''
    s+=' sb $zero,0xa($s0)\n' if D else ' sb $zero,0x32e($s0)\n'
    s+=f'''
 lw $v0,{o['P']}($s0)
{L('ret')}:
 lw $ra,0x3c($sp)
 lw $s3,0x38($sp)
 lw $s4,0x34($sp)
 lw $s5,0x30($sp)
 lw $s6,0x2c($sp)
 lw $s7,0x28($sp)
 lw $s0,0x24($sp)
 lw $s1,0x20($sp)
 lw $s2,0x1c($sp)
 addiu $sp,$sp,0x40
 j {RET}
 nop
# 글자 읽기 -> v0 (읽은 만큼 나아감, 끝은 16비트일 때 그대로)
{L('getc')}:
'''
    if D: s+=f'''
 andi $t0,$s2,0x80
 beqz $t0,{L('g1')}
 nop
 j {GETC}
 nop
{L('g1')}:
'''
    s+=f'''
 lw $t0,{o['P']}($s0)
 lhu $v0,0($t0)
 ori $t1,$zero,0xffff
 beq $v0,$t1,{L('g2')}
 addiu $t0,$t0,2
 sw $t0,{o['P']}($s0)
{L('g2')}:
 jr $ra
 nop
# 이번 글자(s6,너비 s7)부터 낱말 끝까지 반각 칸 수 -> v0
{L('meas')}:
 addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 lw $t0,{o['P']}($s0)
 sw $t0,0x18($sp)
'''
    if D: s+=f'''
 lui $t0,{hi(CNT)}
 lbu $t0,{lo(CNT)}($t0)
 sb $t0,0x14($sp)
'''
    s+=f'''
 sw $s7,0x10($sp)
 lhu $t0,2($s4)
 bnez $t0,{L('q2')}
 nop
{L('q1')}:
 jal {L('getc')}
 nop
 ori $t0,$zero,0xffff
 beq $v0,$t0,{L('q2')}
 ori $t0,$zero,0x4000
 beq $v0,$t0,{L('q2')}
 andi $t0,$v0,0x7ff
 beqz $t0,{L('q2')}
 andi $v0,$v0,0xfff
 ori $t0,$zero,{V['SP']}
 beq $v0,$t0,{L('q2')}
 lw $t1,0x10($sp)
 addiu $t0,$v0,-0x908
 sltiu $t0,$t0,4
 bnez $t0,{L('q3')}
 andi $t0,$v0,0x800
 beqz $t0,{L('q4')}
 addiu $t2,$v0,-0x901
 sltiu $t2,$t2,7
 bnez $t2,{L('q4')}
 nop
 b {L('q5')}
 addiu $t1,$t1,1
{L('q4')}:
 addiu $t1,$t1,2
{L('q5')}:
 slt $t0,$s1,$t1
 beqz $t0,{L('q1')}
 sw $t1,0x10($sp)
 b {L('q2')}
 nop
{L('q3')}:
 addiu $t1,$t1,1
 sw $t1,0x10($sp)
{L('q2')}:
 lw $t0,0x18($sp)
 sw $t0,{o['P']}($s0)
'''
    if D: s+=f'''
 lbu $t0,0x14($sp)
 lui $at,{hi(CNT)}
 sb $t0,{lo(CNT)}($at)
'''
    s+=f'''
 lw $v0,0x10($sp)
 lw $ra,0x1c($sp)
 jr $ra
 addiu $sp,$sp,0x20
# 그리기 a0 위젯 a1 반각열 a2 행 s6 글자
{L('draw')}:
'''
    if D: s+=f'''
 lh $t0,{TY}($s0)
 ori $t1,$zero,6
 bne $t0,$t1,{L('drawb')}
 nop
 {'nop' if S else 'addiu $a1,$a1,6'}
'''
    s+=f'''
{L('drawb')}:
 lh $t0,0x44($a0)
 lh $t1,0x46($a0)
 sll $t0,$t0,1
 mult $t0,$t1
 mflo $t1
 sll $a2,$a2,16
 sra $a2,$a2,16
 mult $t0,$a2
 mflo $t2
 beqz $t1,{L('d9')}
 addu $t2,$t2,$a1
 divu $zero,$t2,$t1
 mfhi $t2
 lw $t3,0x58($a0)
 sll $t2,$t2,1
 addu $t3,$t3,$t2
 lhu $t4,{o['C']}($s0)
 sll $t4,$t4,12
 or $t4,$t4,$s6
 sh $t4,0($t3)
 andi $t5,$s6,0x800
 bnez $t5,{L('d9')}
 ori $t5,$zero,0x800
 sll $t1,$t1,1
 addiu $t2,$t2,2
 beq $t2,$t1,{L('d9')}
 nop
 sh $t5,2($t3)
{L('d9')}:
 jr $ra
 nop
'''
    if D: s+=f'''
{L('binc')}:
 addiu $a2,$a2,1
 slti $t0,$a2,0x401
 bnez $t0,{L('bi')}
 nop
 addiu $a2,$a2,-0x100
{L('bi')}:
 jr $ra
 sh $a2,{LY}($s0)
'''
    return s
def common(V):
    G=V['G']
    return f'''
# 조사: a0 = 0x901~0x907 -> v0 글자코드(0=없음)
josa:
 lhu $t0,0($s4)
 andi $t1,$t0,0x7ff
 beqz $t1,j2
 ori $t2,$zero,0
 # 받침표: 2비트씩, 전각은 0~0x6bf, 반각은 +{HG}
 andi $t3,$t0,0x800
 beqz $t3,j1
 nop
 addiu $t1,$t1,{HG}
j1:
 srl $t3,$t1,2
 lui $t4,{hi(V['FT'])}
 addu $t4,$t4,$t3
 lbu $t4,{lo(V['FT'])}($t4)
 andi $t1,$t1,3
 sll $t1,$t1,1
 srlv $t4,$t4,$t1
 andi $t2,$t4,3
j2:
 # t2: 0 받침없음 1 ㄹ 2 받침
 addiu $t0,$a0,-0x901
 ori $t1,$zero,4
 bne $t0,$t1,j3
 nop
 # 으로/로
 ori $t1,$zero,2
 bne $t2,$t1,j3
 ori $t2,$zero,0
 ori $t2,$zero,{V['로']}
 sh $t2,2($s4)
 jr $ra
 ori $v0,$zero,{V['으']}
j3:
 sltu $t2,$zero,$t2
 sll $t0,$t0,2
 sll $t2,$t2,1
 addu $t0,$t0,$t2
 lui $v0,{hi(V['JT'])}
 addu $v0,$v0,$t0
 jr $ra
 lhu $v0,{lo(V['JT'])}($v0)
'''
def strw():
    """문자열 출력 두 함수(boot 0x8000539c, 0x80005430)의 새 본체. 0x90c 줄바꿈, 0x90d 다음 주소로 이어 읽기"""
    return """
strw2:
 lw $t0,0x10($sp)
 sll $t8,$a3,12
 b strwc
 move $a3,$t0
strw1:
 ori $t8,$zero,0
strwc:
 lh $t0,0x44($a0)
 lh $t1,0x46($a0)
 sll $a1,$a1,16
 sra $a1,$a1,15
 sll $a2,$a2,16
 sra $a2,$a2,16
 sll $t0,$t0,1
 mult $t0,$t1
 mflo $t1
 mult $t0,$a2
 mflo $a2
 lw $t9,0x58($a0)
 beqz $t1,s9
 addu $a2,$a2,$a1
s1:
 srl $t2,$a3,29
 ori $v1,$zero,5
 beq $t2,$v1,s6
 nop
 lhu $v0,0($a3)
s7:
 ori $v1,$zero,0xffff
 beq $v0,$v1,s9
 addiu $a3,$a3,2
 ori $v1,$zero,0x90d
 beq $v0,$v1,s4
 ori $v1,$zero,0x90c
 bne $v0,$v1,s5
 addiu $t2,$a2,-1
 divu $zero,$t2,$t0
 mflo $t2
 addiu $t2,$t2,1
 mult $t2,$t0
 mflo $a2
 b s1
 addu $a2,$a2,$a1
s4:
 lhu $t2,0($a3)
 andi $v1,$t2,0xc000
 ori $t3,$zero,0x8000
 bne $v1,$t3,s5
 lhu $t3,2($a3)
 sll $t2,$t2,16
 b s1
 or $a3,$t2,$t3
s5:
 andi $t6,$v0,0x800
 divu $zero,$a2,$t1
 mfhi $t2
 beqz $t8,s8
 addiu $a2,$a2,1
 andi $v0,$v0,0xfff
 or $v0,$v0,$t8
s8:
 sll $t2,$t2,1
 addu $t2,$t2,$t9
 bnez $t6,s1
 sh $v0,0($t2)
 addiu $a2,$a2,1
 ori $t3,$zero,0x800
 b s1
 sh $t3,2($t2)
s6:
 # 카트리지에서 직접 읽기(0xB.......): 인터럽트를 막고 PI가 쉴 때 낱말로
 mfc0 $t4,$12
 addiu $t2,$zero,-2
 and $t2,$t4,$t2
 mtc0 $t2,$12
 nop
 nop
 nop
 lui $t2,0xa460
s6a:
 lw $t3,0x10($t2)
 andi $t3,$t3,3
 bnez $t3,s6a
 addiu $t2,$zero,-4
 and $t2,$a3,$t2
 lw $t3,0($t2)
 mtc0 $t4,$12
 andi $t2,$a3,2
 bnez $t2,s7
 andi $v0,$t3,0xffff
 b s7
 srl $v0,$t3,16
s9:
 jr $ra
 nop
"""
def objf():
    """물체에 붙은 글자 그리기(boot 0x8000b030)의 한 글자 읽기: 0x90d 이어 읽기. 결과 a1, fp 갱신, at=0x80030000"""
    return """
obj1:
 addiu $fp,$fp,2
obj0:
 srl $t2,$fp,29
 ori $v1,$zero,5
 beq $t2,$v1,o6
 nop
 lhu $a1,0($fp)
o7:
 ori $v1,$zero,0x90d
 bne $a1,$v1,o9
 nop
 lhu $t2,2($fp)
 andi $v1,$t2,0xc000
 ori $t3,$zero,0x8000
 bne $v1,$t3,o9   # 임시 글꼴 번호가 우연히 0x90d인 때
 lhu $t3,4($fp)
 sll $t2,$t2,16
 b obj0
 or $fp,$t2,$t3
o6:
 mfc0 $t4,$12
 addiu $t2,$zero,-2
 and $t2,$t4,$t2
 mtc0 $t2,$12
 nop
 nop
 nop
 lui $t2,0xa460
o6a:
 lw $t3,0x10($t2)
 andi $t3,$t3,3
 bnez $t3,o6a
 addiu $t2,$zero,-4
 and $t2,$fp,$t2
 lw $t3,0($t2)
 mtc0 $t4,$12
 andi $t2,$fp,2
 bnez $t2,o7
 andi $a1,$t3,0xffff
 b o7
 srl $a1,$t3,16
o9:
 jr $ra
 lui $at,0x8003
"""
def stubs(rom,ln,w1,w2):
    """boot의 두 함수 자리에 놓을 것: {주소: 바이트}, 적재 스텁 주소"""
    st=0x800053a4
    b=asm(f"""
 addiu $sp,$sp,-0x18
 sw $ra,0x14($sp)
 lui $a0,{rom>>16}
 ori $a0,$a0,{rom&0xffff}
 lui $a1,{hi(BASE)}
 addiu $a1,$a1,{lo(BASE)}
 jal 0x80003e20
 ori $a2,$zero,{ln}
 lw $ra,0x14($sp)
 j 0x8001a930
 addiu $sp,$sp,0x18
""",st); assert len(b)<=0x80005430-st
    J=lambda a:asm(f" j {a}\n nop",0x80005000)
    return {0x8000539c:J(w1),st:b,0x80005430:J(w2)},st
def walk(at):
    """main 0x8013b99c: 캠프 해설 문자열의 글자를 경기용 글꼴 캐시에 모으기(0x90d 주소 이어 읽기를 따라감)"""
    r=asm('''
 addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 sw $s0,0x10($sp)
 sw $s1,0x14($sp)
 sw $s2,0x18($sp)
 lui $s0,0x8018
 addiu $s0,$s0,0x2fd0
w1:
 lw $s1,0($s0)
 lui $t0,0x8018
 addiu $t0,$t0,0x2fcc
 beq $s1,$t0,w9
 addiu $s0,$s0,4
w2:
 lhu $s2,0($s1)
 ori $t0,$zero,0xffff
 beq $s2,$t0,w1
 addiu $s1,$s1,2
 ori $t0,$zero,0x90d
 bne $s2,$t0,w3
 andi $t0,$s2,0x800
 lhu $t1,0($s1)
 lhu $t2,2($s1)
 sll $t1,$t1,16
 b w2
 or $s1,$t1,$t2
w3:
 bnez $t0,w2
 sltiu $t0,$s2,0x181
 bnez $t0,w2
 nop
 jal 0x8013b94c
 move $a0,$s2
 andi $v0,$v0,0xff
 bnez $v0,w2
 nop
 lui $a1,0x801a
 lhu $a1,0xaa0($a1)
 jal 0x8013b72c
 move $a0,$s2
 lui $a1,0x801a
 lhu $a1,0xaa0($a1)
 jal 0x8013b6b8
 move $a0,$s2
 lui $t0,0x801a
 lhu $v0,0xaa0($t0)
 addiu $v0,$v0,1
 b w2
 sh $v0,0xaa0($t0)
w9:
 lw $ra,0x1c($sp)
 lw $s0,0x10($sp)
 lw $s1,0x14($sp)
 lw $s2,0x18($sp)
 jr $ra
 addiu $sp,$sp,0x20
''',at); return r
def build(M,H,final):
    """final(code)->0/1/2"""
    import struct
    p=BASE; V={}
    V['G']=p; p+=16
    h=lambda L:b''.join(struct.pack('>H',x) for x in L)
    out=bytearray(16); out[4]=1; out[12]=1
    def add(n,b):
        nonlocal p
        while len(out)&3: out.append(0)
        V[n]=BASE+len(out); out.extend(b)
    add('PT',h([H['.'],H[','],H['!'],H['?']]))
    add('CL',h([H[c] for c in ')"\'」']+[0]))
    add('JT',h([M['는'],M['은'],M['가'],M['이'],M['를'],M['을'],M['와'],M['과'],M['로'],M['로'],M['야'],M['아'],0,M['이']]))
    ft=bytearray((HG+0x100+3)//4)
    for i in range(HG+0x100):
        ft[i>>2]|=final(i if i<HG else 0x800|(i-HG))<<(2*(i&3))
    add('FT',ft)
    while len(out)&15: out.append(0)
    V.update({'SP':0x8fe,'.':H['.'],'!':H['!'],'?':H['?'],'로':M['로'],'으':M['으']})
    ent={}
    for k in 'DE':
        while len(out)&7: out.append(0)
        ent[k]=BASE+len(out); out.extend(asm(body(k,V)+common(V).replace('josa','josa').replace('j1','%sj1'%k).replace('j2','%sj2'%k).replace('j3','%sj3'%k),BASE+len(out)))
    while len(out)&7: out.append(0)
    at=BASE+len(out); c=asm(strw(),at); out.extend(c); ent['strw2']=at; ent['strw1']=at+16
    at=BASE+len(out); out.extend(asm(objf(),at)); ent['obj1']=at; ent['obj0']=at+4
    ent['walk']=BASE+len(out); out.extend(walk(ent['walk']))
    return bytes(out),ent,V
if __name__=='__main__':
    import sys; sys.path.insert(0,'tools')
    from ko import *
    M,*_=build_map(); M.setdefault('으',0x81)
    b,e,V=build(M,H,lambda c:0); print(len(b),{k:hex(v) for k,v in e.items()},hex(LIM-BASE))
