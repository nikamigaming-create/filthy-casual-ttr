"""Recheck local TTWVR 1.3h2 / h4 / 1.3.1 x86 call contracts. No DLL is executed.

Requires capstone and pefile. Resolve the RVAs from the adapter headers so
there is no independent set of offsets to go stale in this test.
"""
import re
import struct
import sys
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import ttr_release as releases


def require(ok,label):
    if not ok:raise RuntimeError(label)


def header(path):
    return re.sub(r'//.*','',(ROOT/path).read_text(encoding='utf8'))


def layout(path,tag,patch):
    tag=tag.replace('130','131') if patch=='131' else tag+patch
    data=header(path).split(tag+'{',1)[1].split('};',1)[0]
    return [int(n,0) for n in re.findall(r'\b(?:0x[\da-fA-F]+|0)\b',data)]


def arguments(line,fn='revision'):
    return [tuple(int(n,16) for n in pair) for pair in re.findall(
        r'\b'+fn+r'\((0x[\da-f]+)u?,\s*(0x[\da-f]+)u?,\s*(0x[\da-f]+)u?\)',line,re.I)]


def targets():
    pairs={}
    for tag,path,indices in (
        ('v130','ttr_gameplay_adapter.hpp',[0,1,3,4,5,6,7,8,10,13,15,16,17,18,19,
                                           22,23,24,25,26,27,28,29,53,54,55]),
        ('layout130','finger_adapter.hpp',[0,1,2,3,11]),
        ('tabs130','eyebot/native_tab_layout.hpp',[0,1,2,3,4,5,6,8,9]),
        ('v130','ttr_rt_layout.hpp',[1,12,15])):
        a,b,c=(layout(path,tag,patch) for patch in ('','h4','131'))
        require(len(a)==len(b)==len(c),path)
        for i in indices:pairs[f'{path}[{i}]']=a[i],b[i],c[i]
    holsters=arguments(header('native-holster-layout.hpp').split('return {b,ttr_field::')[1].split('};')[0])
    for i in (4,5,6,8):pairs[f'holsters.{i}']=holsters[i]
    pose=header('pool-vr/player_pose.hpp')
    pairs['height']=arguments(pose.split('height=ttr_field::')[1])[0]
    pairs['point'],pairs['solve']=arguments(pose.split('pointTarget=ttr_field::')[1].split(';')[0])
    pairs['pool clone']=arguments(header('pool-vr/adapter.hpp').split('cloneRva=')[1])[0]
    pairs['pool slots']=arguments(header('pool-vr/equipment_adapter.hpp').split('slots=')[1])[0]
    pairs['projectile']=arguments(header('archery/adapter.hpp').split('!enters(ctor,')[1])[0]
    outer=header('finger_adapter.hpp').split('outer13,sizeof outer13')[0]
    pairs['grip']=arguments(outer,'at')[-1]
    pairs['grab tail']=arguments(header('build_adapter.hpp').split('branch(x.grab+23,')[1],'site')[0]
    site,count,_=arguments(header('stim_grab_adapter.hpp'))
    pairs['Live-Stim count']=count
    require(len(set(pairs.values()))==len(pairs)==56,('Review ABI coverage',len(pairs)))
    return pairs


class Image:
    def __init__(self,revision,patch):
        name,expected,_,stamp,size,_=releases.PATCHES[revision]
        path=releases.MO/'mods'/name/releases.PLUGIN
        require(releases.sha(path)==expected,('Unknown TTWVR image',revision))
        pe=pefile.PE(str(path),fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
        require(pe.FILE_HEADER.Machine==0x14c and pe.FILE_HEADER.TimeDateStamp==stamp and
                pe.OPTIONAL_HEADER.SizeOfImage==size,revision)
        self.base=pe.OPTIONAL_HEADER.ImageBase
        self.rel={e.rva for section in pe.DIRECTORY_ENTRY_BASERELOC for e in section.entries if e.type==3}
        self.data=pe.get_memory_mapped_image()
        self.code=[(s.VirtualAddress,s.VirtualAddress+s.Misc_VirtualSize) for s in pe.sections
                   if s.Characteristics & 0x20000000]
        pe.close()
        mapping=header('xrsim/ttr_tracking_isolation.hpp').split('::V'+('131' if patch=='131' else '130'+patch)+': mappingNameRva=')[1]
        name=int(mapping.split(';',1)[0],16)
        require(self.data.startswith('VirtualDesktop.BodyState\0'.encode('utf-16-le'),name),revision)
        push=b'\x68'+struct.pack('<I',self.base+name)+b'\x6a\x00\x6a\x04'
        require(self.data.count(push)==1,('Mapping reference',revision))
        self.md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)

    def instructions(self,start):
        end,=(hi for lo,hi in self.code if lo<=start<hi)
        end=min(end,start+0x90000)
        todo=[start]
        found={}
        while todo:
            p=todo.pop()
            if p-start in found or not start<=p<end:continue
            next_ip=p
            for ip,n,m,operand in self.md.disasm_lite(self.data[p:min(p+8192,end)],p):
                next_ip=ip+n
                if ip-start in found:break
                raw=bytearray(self.data[ip:ip+n])
                for k in range(n-3):
                    if ip+k in self.rel:raw[k:k+4]=bytes(4)
                if m in ('call','jmp') and n==5 and operand.startswith('0x'):
                    raw[1:]=bytes(4)
                found[ip-start]=(bytes(raw),m,operand)
                if m.startswith('j') and operand.startswith('0x'):todo.append(int(operand,16))
                if m in ('ret','int3','jmp','ud2','iret'):break
            else:
                if p<next_ip<end:todo.append(next_ip)
        require(found and found[0][1]!='int3',('Entry',start))
        return found


def compare(a,b,pairs,first):
    changes=[]
    total=0
    for name,revisions in pairs.items():
        left,right=a.instructions(revisions[first]),b.instructions(revisions[first+1])
        require(left.keys()==right.keys(),('Instruction boundaries',name))
        total+=len(left)
        for offset,(old,m,op) in left.items():
            new,m2,op2=right[offset]
            require(m==m2 and (m!='ret' or op==op2),('Opcode or return cleanup',name))
            if old!=new:changes.append((name,m,op,op2))
    return changes,total


def main():
    images=Image('1.3h2',''),Image('1.3h4','h4'),Image('1.3.1','131')
    # Two one-argument cdecl calls coalesce their stack cleanup. The second
    # push is the sole player argument to the native wrist light update.
    light=images[-1]
    fields=layout("ttr_gameplay_adapter.hpp","v130","131")
    require({op for _,m,op in light.instructions(fields[0]).values() if m=="ret"}=={""},
            "1.3.1 manager cdecl return")
    for field,recv in ((7,"esi, ecx"),(8,"edi, ecx")):
        ops=[(m,op) for _,m,op in light.instructions(fields[field]).values()]
        require(("mov",recv) in ops and ("mov","al, 1") in ops and ("xor","al, al") in ops
                and {op for m,op in ops if m=="ret"}=={"0x10"},
                ("1.3.1 grip thiscall, four stack arguments, success and failure in AL",field))
    print("1.3.1 grip and raw grip checked receiver, return value and stack cleanup")
    entry,site1,site2=layout('ttr_rt_layout.hpp','v130','131')[1:4]
    for site in (site1,site2):
        require(light.data[site-7:site-5]==b'\x57\xe8' and light.data[site-1:site+1]==b'\x57\xe8'
                and site+5+struct.unpack_from('<i',light.data,site+1)[0]==entry
                and light.data[site+5:site+8]==b'\x83\xc4\x08','Wrist-light caller')
    body=light.instructions(entry)
    require({op for _,m,op in body.values() if m=='ret'}=={''}
            and [op for _,_,op in body.values() if '[ebp +' in op]==['eax, dword ptr [ebp + 8]'],
            'Wrist-light cdecl player argument and cleanup')
    print('1.3.1 wrist light checked both callers, player argument and cdecl return')
    # The vehicle and arm paths both remove a world transform on one joint.
    # A single pushed argument follows 0x64 bytes of space and a saved EDI.
    unpin=layout('ttr_gameplay_adapter.hpp','v130','131')[16]
    body=light.instructions(unpin)
    require(light.data[unpin:unpin+8]==b'\x83\xec\x64\x33\xc9\x57\x8b\x3d'
            and {op for _,m,op in body.values() if m=='ret'}=={''}
            and any(m=='mov' and op=='edx, dword ptr [esp + 0x6c]' for _,m,op in body.values()),
            'Remove world override argument or return')
    callers=[m.start() for m in re.finditer(rb'[\x50-\x57]\xe8....\x83\xc4\x04',light.data,re.S)
             if m.start()+6+struct.unpack_from('<i',m[0],2)[0]==unpin
             and any(lo<=m.start()<hi-9 for lo,hi in light.code)]
    require(len(callers)==20,'Check native single-node callers again')
    print('1.3.1 one-node pose override checked 20 callers, one argument and cdecl cleanup')
    # Off-body holsters on the current host use the live position and
    # horizontal forward vector, then convert a three-float local offset.
    head=header('native-holster-layout.hpp')
    def constant(key):
        return int(re.search(r'\b'+key+r'=(0x[0-9a-f]+)',head)[1],16)
    for name,width in [('headFrame',12),('headPoint',20)]:
        site=constant(name+'Call131')
        func=constant(name+'131')
        require(light.data[site]==0xe8 and
                site+5+struct.unpack_from('<i',light.data,site+1)[0]==func and
                light.data[site+5:site+8]==bytes((0x83,0xc4,width)),name+' call cleanup')
        body=light.instructions(func)
        require({op for _,m,op in body.values() if m=='ret'}=={''},name+' cdecl return')
        if name=='headFrame':
            require({'eax, dword ptr [ebp + 8]','edi, dword ptr [ebp + 0xc]',
                     'ebx, dword ptr [ebp + 0x10]','xmm4, dword ptr [eax + 0x2c]'}.issubset(
                    {op for _,m,op in body.values() if m in ('mov','movss')}),'Head frame arguments')
        else:
            require({'eax, dword ptr [esp + 0x54]','edx, dword ptr [esp + 0x58]',
                     'ecx, dword ptr [esp + 0x5c]','eax, dword ptr [esp + 0x60]',
                     'xmm3, dword ptr [esp + 0x64]'}.issubset(
                    {op for _,m,op in body.values() if m in ('mov','movss')}),'Head frame point arguments')
    print('1.3.1 head-relative holsters checked frame, point, arguments and stack cleanup')
    pairs=targets()
    circle,count,latch=arguments(header('stim_grab_adapter.hpp'))
    for n,image in enumerate(images):
        p=circle[n]
        hit=image.data[p-0x87:p-0x85]
        require(hit==b'\x76\x7d' and p-0x85+hit[1]==p-8,'Live-Stim radius branch')
        require(image.data[p-8:p]==b'\x57\xc6\x86'+struct.pack('<I',image.base+latch[n])+b'\1',
                'Live-Stim EDI player and ESI grip latch')
        require(image.data[p:p+12]==b'\xe8'+struct.pack('<i',count[n]-p-5)+b'\x83\xc4\4\x85\xc0\x7f\x17',
                'Live-Stim count call, caller cleanup and result')
    changes,total=compare(images[0],images[1],pairs,0)
    require(len(changes)==1 and changes[0][0]=='ttr_gameplay_adapter.hpp[10]' and
            all('esi +' in operand for operand in changes[0][2:]),('Review operand drift',changes[:4]))
    print('1.3h2 to 1.3h4:',len(pairs),'x86 entries,',total,'reachable instructions, identical return cleanup.')
    print('One frame-internal displacement differs',changes[0])
    # 1.3.1 recompiled the composite profile selection. It is a checked
    # instruction site, not an entry, so pin its exact form on both builds.
    profile=pairs.pop('ttr_rt_layout.hpp[12]')
    name=tuple(layout('ttr_rt_layout.hpp','v130',p)[13] for p in ('','h4','131'))
    for image,p,text,form in zip(images,profile,name,(b'\xbe',b'\xbe',b'\x0f\x44\xc5\x50')):
        require(image.data[p:p+5]==b'\xb8'+struct.pack('<I',image.base+text) and
                image.data[text:text+7]==b'ps_3_0\0' and image.data[p+5:p+5+len(form)]==form and
                (len(form)==4 or image.data[p+10:p+14]==b'\x0f\x44\xc6\x50'),'Composite profile selection')
    changes,total=compare(images[1],images[2],pairs,1)
    require(not changes,('Review 1.3.1 operand drift',changes[:4]))
    print('1.3h4 to 1.3.1:',len(pairs),'x86 entries,',total,'reachable instructions, no operand or cleanup change.')


if __name__=='__main__':main()
