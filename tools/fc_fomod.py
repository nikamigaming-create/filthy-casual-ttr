"""Generate native FOMOD 5 and read back its visible pages, selection rules and priority."""
from xml.etree import ElementTree as ET
from fc_catalog import MODS, MODES, QUICK, EXTENDED, PAGES, MASTER_SET, Mod, folders, choice_name
from collections import defaultdict
from html import escape

XSI='http://www.w3.org/2001/XMLSchema-instance'
ET.register_namespace('xsi',XSI)
TITLE='Filthy Casuals - TTWVR 1.3.1'
VERSION='1.3.1-playtest'
CONFIG='fomod/ModuleConfig.xml'
INFO='fomod/info.xml'
tag=ET.SubElement
def require(ok,why):
    if not ok:raise ValueError(why)

def group(parent,name,style='SelectAny'):
    return tag(tag(parent,'group',name=name,type=style),'plugins',order='Explicit')

def step(parent,name,visible=None):
    page=tag(parent,'installStep',name=name)
    if visible:emit(tag(page,'visible',operator='And'),visible)
    return tag(page,'optionalFileGroups',order='Explicit')

def flag(key,value='yes'):return ('flagDependency',dict(flag=key,value=value))
def active(name,state='Active'):return ('fileDependency',dict(file=name,state=state))
def many(op,conditions):
    items=list(conditions)
    if not items:raise ValueError('Empty dependency')
    if len(items)==1:return items[0]
    return op,items

def emit(element,rule):
    kind,children=rule
    if kind in ('And','Or'):
        if not len(element) and element.tag in ('visible','dependencies') and not element.get('operator'):
            element.set('operator',kind)
            dest=element
        else:dest=tag(element,'dependencies',operator=kind)
        for c in children:emit(dest,c)
    else:tag(element,kind,**children)

def condition(parent,rule):
    elem=tag(parent,'dependencies')
    emit(elem,rule)
    if not elem.get('operator'):elem.set('operator','And')
    return elem

def option(parent,key,item,art,kind='Optional',value='yes',setting=None,caption=None):
    opt=tag(parent,'plugin',name=item.title if caption is None else caption)
    text=item.summary
    if len(item.masters)>3:text+=' Activate all requirements in MO2 first. See the install guide for exact filenames.'
    elif item.masters:text+=' Activate first in MO2 - '+', '.join(item.masters)+'.'
    if setting:text+=' Enable after installing - '+', '.join(setting)+'.'
    # QTextEdit in MO2 accepts self-contained Qt rich text. Keep filenames
    # and labels escaped. No web resources or controller style overrides.
    status='LOADOUT' if key=='Route' else ('PREVIEW' if kind=='NotUsable' else 'MODULE')
    body=escape(text)
    title=escape(item.title.upper())
    tag(opt,'description').text=(
        '<html><body style="background-color:#071911; color:#c0f5cd; font-family:Consolas">'
        '<p style="margin:5px"><b style="color:#6ce499">&gt; '+status+' &nbsp;/&nbsp; '+title+'</b></p>'
        '<p style="margin:5px">'+body+'</p></body></html>')
    tag(opt,'image',path=art)
    if kind!='NotUsable':
        tag(tag(opt,'conditionFlags'),'flag',name=key).text=value
    descriptor=tag(opt,'typeDescriptor')
    if item.masters:
        dep=tag(descriptor,'dependencyType')
        tag(dep,'defaultType',name='NotUsable')
        p=tag(tag(dep,'patterns'),'pattern')
        condition(p,many('And',[active(n) for n in item.masters]))
        tag(p,'type',name=kind)
    else:
        tag(descriptor,'type',name=kind)
    return opt

def config(locked,plugins,*,pages=PAGES,modes=MODES,quick=QUICK,expanded=EXTENDED,title=TITLE):
    # A player package may expose only a closed subset of the development
    # catalog. Do not emit hidden providers or references to excluded files.
    offered={key for _,sections in pages for _,options in sections for key in options}
    require(set(quick)<=offered and set(expanded)<=offered,'Preset outside the offered catalog')
    require(all(set(MODS[k].requires)<=offered for k in offered),'Missing module dependency')
    root=ET.Element('config',{f'{{{XSI}}}noNamespaceSchemaLocation':'http://qconsulting.ca/fo3/ModConfig5.0.xsd'})
    tag(root,'moduleName').text=title
    cards={}
    def art(key,item,page):
        path='fomod/images/'+key+'.png'
        cards[path]=(item,page,len(cards))
        return path
    tag(root,'moduleImage',path=art('cover',Mod('Filthy Casuals','', 'quick','TTWVR 1.3.1'),'INSTALLER'),showImage='true')
    tag(tag(root,'requiredInstallFiles'),'folder',source='Readme',destination='')
    steps=tag(root,'installSteps',order='Explicit')
    home=step(steps,'FILTHY CASUALS  /  TTWVR 1.3.1')
    menu=group(home,'01   Select a loadout','SelectExactlyOne')
    for mode,item in modes.items():
        option(menu,'Route',item,art(mode,item,'LOADOUT'),'Recommended' if mode=='quick' else 'Optional',mode)
    for i,(page,sections) in enumerate(pages,1):
        groups=step(steps,f'{i:02d}  /  {page}',flag('Route','custom'))
        for section,options in sections:
            items=group(groups,section)
            for key in options:
                item=MODS[key]
                need=sorted(p for folder in folders([key]) for p in plugins.get(folder,()))
                option(items,key,item,art(key,item,page),setting=need,caption=choice_name(key))
        if i==len(pages) and locked:
            item=Mod('View upcoming projects','Show a read-only page of work in progress. This adds no files.','lock','PREVIEW ONLY')
            option(group(groups,'Optional preview'),'Roadmap',item,art('roadmap',item,'PREVIEW'))
    if locked:
        rows=group(step(steps,'Upcoming projects',many('And',[flag('Route','custom'),flag('Roadmap')])),
                   'Preview only. These projects are not included.')
        for i,(name,text) in enumerate(locked):
            item=Mod(name,text,'lock','NOT INCLUDED')
            option(rows,'',item,art(f'future-{i}',item,'PREVIEW'),'NotUsable',caption='[X] '+name)
    patterns=tag(tag(root,'conditionalFileInstalls'),'patterns')
    # Each payload folder has exactly one rule. Even when multiple modules need it,
    # MO2 can never encounter duplicate copies of a DLL or two writers for an INI.
    providers=defaultdict(list)
    for k in MODS:
        if k not in offered:continue
        for folder in folders([k])-{'Readme'}:providers[folder].append(k)
    for folder,keys in sorted(providers.items()):
        rules=[]
        if folder in folders(quick):rules.append(flag('Route','quick'))
        extended=[k for k in keys if k in expanded]
        if extended:
            tests=[flag('Route','extended')]
            if all(MODS[k].masters for k in extended):
                checks=sorted({MODS[k].masters for k in extended})
                tests.append(many('Or',[many('And',[active(n) for n in check]) for check in checks]))
            if folder=='Standard' and 'Archery' in expanded:
                tests.append(many('Or',[active(n,state) for n in MODS['Archery'].masters for state in ('Inactive','Missing')]))
            rules.append(many('And',tests))
        checks=[flag('Route','custom'),many('Or',[flag(k) for k in keys])]
        if folder=='Standard' and 'Archery' in offered:checks.append(flag('Archery',''))
        rules.append(many('And',checks))
        pattern=tag(patterns,'pattern')
        condition(pattern,many('Or',rules))
        tag(tag(pattern,'files'),'folder',source=folder,destination='')
    ET.indent(root,space='  ')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True),cards

def matches(dep,flags,active_plugins):
    op=dep.get('operator','And')
    require(op in ('And','Or'),'Unknown operator')
    def test(node):
        if node.tag=='flagDependency':return flags.get(node.get('flag'),'')==node.get('value')
        if node.tag=='fileDependency':
            expected=node.get('state')
            return active_plugins.get(node.get('file').casefold(),'Missing')==expected
        if node.tag=='dependencies':return matches(node,flags,active_plugins)
        raise ValueError('Unknown condition '+node.tag)
    return (all if op=='And' else any)(test(c) for c in dep)

def kind(opt,flags,states):
    fixed=opt.find('typeDescriptor/type')
    if fixed is not None:return fixed.get('name')
    dynamic=opt.find('typeDescriptor/dependencyType')
    for p in dynamic.findall('patterns/pattern'):
        if matches(p.find('dependencies'),flags,states):
            return p.find('type').get('name')
    return dynamic.find('defaultType').get('name')

def simulate(doc,mode='quick',picked=(),active_plugins=MASTER_SET,inactive=(),preview=False):
    """Evaluate the emitted XML, including hidden pages after Back and disabled items."""
    require(mode in MODES,'Expected one route')
    flags={}
    pages=[]
    chosen=set()
    states={n.casefold():'Inactive' for n in inactive}
    states.update({n.casefold():'Active' for n in active_plugins})
    jobs=list(doc.findall('requiredInstallFiles/folder'))
    for page in doc.findall('installSteps/installStep'):
        guard=page.find('visible')
        if guard is not None and not matches(guard,flags,states):continue
        pages.append(page.get('name'))
        for grp in page.findall('optionalFileGroups/group'):
            count=0
            for opt in grp.findall('plugins/plugin'):
                if kind(opt,flags,states)=='NotUsable':continue
                flag_node=opt.find('conditionFlags/flag')
                key=flag_node.get('name')
                value=flag_node.text
                checked=(value==mode if key=='Route' else preview if key=='Roadmap' else key in picked)
                if not checked:continue
                flags[key]=value
                count+=1
                if key not in ('Route','Roadmap'):chosen.add(key)
                jobs+=opt.findall('files/folder')
            if grp.get('type')=='SelectExactlyOne':require(count==1,'Pick one route')
    for pattern in doc.findall('conditionalFileInstalls/patterns/pattern'):
        if matches(pattern.find('dependencies'),flags,states):jobs+=pattern.findall('files/folder')
    sources=[f.get('source') for f in jobs]
    require(len(sources)==len(set(sources)),'Multiple jobs for one folder')
    return set(sources),pages,chosen

def file_map(names):
    result=defaultdict(dict)
    for name in names:
        folder,rel=name.split('/',1)
        require(rel.casefold() not in result[folder],f'Duplicate {name}')
        result[folder][rel.casefold()]=name
    return result

def resolve_files(mapping,selected):
    disk={}
    for folder in sorted(selected):
        require(folder in mapping and mapping[folder],'Missing '+folder)
        for path,member in mapping[folder].items():
            require(path not in disk,'Collision at '+path)
            disk[path]=member
    return disk
