'''Run only as a disposable MO2 test plugin, never in a user's organizer.'''
from pathlib import Path
import json
import os
import sys
import time
import traceback

import mobase
from PyQt6.QtCore import QTimer, QEvent, QCoreApplication
from PyQt6.QtGui import QHoverEvent, QTextDocument
from PyQt6.QtWidgets import QApplication, QAbstractButton, QLabel, QDialog, QCheckBox, QRadioButton, QMessageBox, QWidget
from PyQt6.QtCore import QPointF

APP=Path(__file__).resolve().parent.parent
WORK=APP.parent
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def note(event,**props):
    with (WORK/'events.jsonl').open('a',encoding='utf8') as f:
        print(json.dumps(dict(time=time.time(),event=event,**props)),file=f)

def hover(button):
    # The FOMOD dialog filters HoverEnter. Enter alone leaves the first
    # description visible. Stay entirely on our own portable Qt desktop.
    pos=QPointF(button.rect().center())
    before=QPointF(-1,-1)
    try:
        event=QHoverEvent(QEvent.Type.HoverEnter,pos,QPointF(button.mapToGlobal(button.rect().center())),before)
    except TypeError:
        event=QHoverEvent(QEvent.Type.HoverEnter,pos,before)
    QCoreApplication.sendEvent(button,event)


def inspect_preview(w,button,n,i):
    hover(button)
    label=w.findChild(QLabel,'screenshotLabel')
    field=w.findChild(QWidget,'descriptionText')
    check(label is not None and field is not None,'Missing preview widgets')
    doc=QTextDocument()
    doc.setHtml(str(button.property('description') or ''))
    expected=' '.join(doc.toPlainText().split())
    if hasattr(field,'toPlainText'):text=field.toPlainText()
    else:
        doc.setHtml(field.text())
        text=doc.toPlainText()
    text=' '.join(text.split())
    path=WORK/f'hover-{n}-{i}.png'
    pix=label.pixmap()
    check(pix and not pix.isNull() and pix.save(str(path)),'Cannot read the displayed preview')
    note('hover',number=n,row=i,option=button.text().replace('&','').strip(),
         checked=button.isChecked(),enabled=button.isEnabled(),
         text=text,match=bool(expected and text==expected),asset=button.property('screenshot') or '')


class Review(mobase.IPlugin):
    def __init__(self):
        super().__init__()
        self.org=self.window=self.timer=None
        self.pending=None
        self.index=0
        self.checkedHome=False
        self.returning=False
        self.revisited=False
        self.previousPage=None
        self.seen=set()
        self.failed=False
    def name(self):return 'FC Installer QA'
    def localizedName(self):return self.name()
    def author(self):return 'Local QA'
    def description(self):return 'Test a disposable FOMOD install in an isolated portable MO2 folder.'
    def version(self):return mobase.VersionInfo(1,0,0,0)
    def settings(self):return []
    def requirements(self):return []
    def init(self,org):
        check(WORK.name=='mo2-qa' and APP.name=='app' and (WORK/'.fc-local-qa').is_file() and
              Path(os.environ.get('FC_MO_QA','')).resolve()==WORK and
              Path(QCoreApplication.applicationFilePath()).resolve().parent==APP, 'Private QA only')
        note('init')
        self.org=org
        self.spec=json.loads((WORK/'spec.json').read_text())
        self.timer=QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(450)
        org.onUserInterfaceInitialized(self.ui)
        return True
    def ui(self,window):
        self.window=window
        note('ready')
        QTimer.singleShot(900,self.run)
    def stop(self):
        self.timer.stop()
        if self.window:self.window.close()
        QTimer.singleShot(600,QApplication.quit)
    def run(self):
        try:
            root=Path(self.org.modsPath()).resolve()
            check(root==APP/'mods','Unexpected mod directory')
            check(self.org.profileName()=='FC Installer QA','Unexpected profile')
            note('start',name=self.spec['route'])
            mod=self.org.installMod(self.spec['file'])
            if not mod:raise RuntimeError('Installer returned no mod')
            note('installed',name=mod.name(),pages=self.index,failed=self.failed)
        except Exception:
            note('error',msg=traceback.format_exc())
        finally:
            QTimer.singleShot(500,self.stop)
    def tick(self):
        try:self.step()
        except Exception:
            note('error',msg=traceback.format_exc())
            self.failed=True
            dialog=QApplication.activeModalWidget()
            if isinstance(dialog,QDialog):dialog.reject()
            else:self.stop()
    def step(self):
        w=QApplication.activeModalWidget()
        if w is None:
            w=next((win for win in QApplication.topLevelWidgets() if win.isVisible() and isinstance(win,QDialog)),None)
        if w is None or not w.isVisible():return
        buttons=[b for b in w.findChildren(QAbstractButton) if b.isVisible()]
        def clean(b):return b.text().replace('&','').strip()
        shown=[clean(b) for b in buttons if clean(b)]
        key=(w.metaObject().className(),w.windowTitle(),tuple(shown))
        if key not in self.seen:
            note('dialog',kind=key[0],title=key[1],controls=[(clean(b),b.objectName(),b.isEnabled(),b.isChecked()) for b in buttons if clean(b)],
                 labels=[t.text()[:140] for t in w.findChildren(QLabel) if t.isVisible() and t.text()][:16],
                 size=[w.width(),w.height()])
            self.seen.add(key)
        switches=[b for b in buttons if isinstance(b,(QCheckBox,QRadioButton))]
        def one(label):return next((b for b in buttons if clean(b).casefold()==label.casefold() and b.isEnabled()),None)
        if self.failed:
            if isinstance(w,QDialog):w.reject()
            return
        if not switches or not any(txt in shown for txt in self.spec['labels']):
            # An unexpected startup notice may be dismissed after review.
            # Only neutral answers on this instance's own modal are accepted.
            reply=WORK/'dismiss.json'
            if reply.is_file():
                req=json.loads(reply.read_text())
                if key[1]==req.get('title') and req.get('button') in ('No','OK','Cancel','Close','Skip'):
                    button=one(req['button'])
                    if button:
                        reply.unlink()
                        button.click()
                        return
            if isinstance(w,QMessageBox):
                # Deliberately omit the system URL handler from this copy.
                if key[1]=='Failed' and 'Failed to start the helper application' in w.text() and one('OK'):
                    one('OK').click()
                    return
                no=one('No')
                if no and ('tutorial' in w.text().lower() or 'nxm' in w.text().lower() or 'update' in w.text().lower()):no.click()
            return
        if self.pending is None:
            if self.spec.get('testBack') and self.index==2 and not self.revisited:
                if not self.returning:
                    back=one('Back')
                    check(back is not None and key!=self.previousPage[0],'Cannot return to first group')
                    self.returning=True
                    back.click()
                    return
                earlier=self.previousPage
                check(key==earlier[0],'Back did not return to first group')
                chosen=[clean(s) for s in switches if s.isChecked()]
                check(chosen and chosen==earlier[1],'Back lost the previous selection')
                check(one('Next') is not None,'No Next after Back')
                note('back',chosen=chosen)
                self.revisited=True
                one('Next').click()
                return
            if self.index==7 and self.spec.get('locked'):
                rows=[b for b in switches if clean(b).startswith('[X] ')]
                check(sorted(clean(b) for b in rows)==sorted(self.spec['locked']),'Missing roadmap entries')
                check(all(not b.isEnabled() and not b.isChecked() for b in rows),'Enabled roadmap item')
                note('preview',disabled=len(rows))
            home='Quick start' in shown
            target=self.spec['route']
            if home:
                if not self.checkedHome:
                    check(any(clean(b)=='Quick start' and b.isChecked() for b in switches),'Quick start was not preselected')
                    self.checkedHome=True
                    w.grab().save(str(WORK/'initial.png'))
                if target!='quick':
                    choice=one('Choose my modules' if target=='custom' else self.spec['expanded'])
                    check(choice is not None,'Missing install route')
                    choice.click()
            else:
                for b in switches:
                    name=clean(b)
                    if name in self.spec['choices']:
                        check(b.isEnabled(),'Choice disabled '+name)
                        if not b.isChecked():b.click()
            # Exercise each preview without clicking any other choice.
            # Restore the selected row last for the wizard screenshots.
            for i,item in enumerate(switches):
                inspect_preview(w,item,self.index+1,i)
            preview=next((b for b in switches if b.isChecked()),switches[0])
            hover(preview)
            self.previewName=clean(preview)
            self.pending=key
            return
        if key[:2]!=self.pending[:2]:
            self.pending=None
            return
        self.pending=None
        self.index+=1
        check(self.index<=9,'Too many wizard pages')
        img=w.grab()
        check(img.save(str(WORK/('page-'+str(self.index)+'.png'))),'No preview')
        images=[(l.objectName(),l.width(),l.height()) for l in w.findChildren(QLabel) if l.isVisible() and l.pixmap() and not l.pixmap().isNull()]
        b=one('Next') or one('Install') or one('Finish') or one('OK')
        if self.index==2:self.previousPage=(key,[clean(s) for s in switches if s.isChecked()])
        note('page',number=self.index,chosen=[clean(s) for s in switches if s.isChecked()],images=images,preview=self.previewName,next=clean(b) if b else '')
        check(b is not None,'Cannot advance wizard')
        b.click()
def createPlugin():return Review()
