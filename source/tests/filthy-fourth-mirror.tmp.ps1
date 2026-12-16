. "$PSScriptRoot/runtime-helpers.ps1"
$qaProcess = (Get-Content "$script:Session/state.json" -Raw | ConvertFrom-Json).pid
$ttrBase = ((Get-Process -Id $qaProcess).Modules | Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Read-WornCategory {
    $state = & python "$PSScriptRoot/native-wrist-state.py" $qaProcess $ttrBase
    if ($LASTEXITCODE -ne 0) { throw 'TTR wrist selector could not be read' }
    return [int](($state -split ' ')[0])
}
function Page { Get-Content "$script:Session/wrist-settings-state.json" -Raw | ConvertFrom-Json }
function Grip {
    Send-XR 'grip r 1'; Start-Sleep -Milliseconds 190
    Send-XR 'grip r 0'; Start-Sleep -Milliseconds 450
}
Send-XR @('capture off','input clear','profile touch','head valid on')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 900
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 350
for ($i=0; $i -lt 6; ++$i) {
    Grip
    if ((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS') { break }
}
Send-XR 'trigger r 0'
Assert-Equal (Page).title 'GENERAL SETTINGS' 'FILTHY General appears on the wrist'
$general = Read-WornCategory
for ($i=0; $i -lt 7 -and (Page).title -ne 'ROBCO VOICE TERMINAL'; ++$i) { Grip }
Assert-Equal (Page).title 'ROBCO VOICE TERMINAL' 'Voice is selected in FILTHY'
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1300
$voice = Read-WornCategory
if(-not ('EyeWindow' -as [type])){
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class EyeWindow {
    delegate bool Walker(IntPtr h, IntPtr p);
    [DllImport("user32")] static extern bool EnumWindows(Walker walk, IntPtr param);
    [DllImport("user32")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder title,int size);
    [DllImport("user32",CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string c,string n);
    public static IntPtr Game(uint pid) {
        IntPtr result=IntPtr.Zero;
        EnumWindows((h,p)=>{
            uint owner;
            GetWindowThreadProcessId(h,out owner);
            if(owner!=pid || !IsWindowVisible(h)) return true;
            var title=new StringBuilder(256);
            GetWindowText(h,title,title.Capacity);
            if(title.ToString().IndexOf("Fallout",StringComparison.OrdinalIgnoreCase)<0 ||
               title.ToString().IndexOf("Simulator",StringComparison.OrdinalIgnoreCase)>=0) return true;
            result=h; return false;
        },IntPtr.Zero);
        return result;
    }
}
'@
}

$gameId=$qaProcess
$env:FC_MIRROR_TEST_OUT="C:/Users/Developer/Documents/Codex/2026-11-07/ho"
$prefix="wrist-fourth-comparison"
$release=Join-Path $script:Session ("release-wrist-view-"+$gameId)
Set-Content "$script:Session/wrist-view-held.txt" $gameId
Write-Output "Wrist-Boy pose ready (game $gameId)"
try {
 Save-Eyes $prefix | Out-Host
 $hwnd=[EyeWindow]::Game($gameId).ToInt64()
 if(!$hwnd){throw 'Could not identify the native Fallout window by title and process'}
 & ffmpeg -nostdin -hide_banner -loglevel error -y -f lavfi -i "gfxcapture=hwnd=${hwnd}:capture_cursor=false:max_framerate=30,hwdownload,format=bgra" -frames:v 1 -threads 1 "$env:FC_MIRROR_TEST_OUT\$prefix-window.png"
 if($LASTEXITCODE){throw 'Window capture failed'}
 $preview=[EyeWindow]::FindWindow('FC_Sim_Composed_Right_Eye','Fallout VR | Simulator right eye').ToInt64()
 if(!$preview -or $preview -eq $hwnd){throw 'Expected separate game and composed-eye windows'}
 & ffmpeg -nostdin -hide_banner -loglevel error -y -f lavfi -i "gfxcapture=hwnd=${preview}:capture_cursor=false:max_framerate=30,hwdownload,format=bgra" -frames:v 1 -threads 1 "$env:FC_MIRROR_TEST_OUT\$prefix-preview.png"
 if($LASTEXITCODE){throw 'Composed desktop window capture failed'}
 Write-Output 'Both desktop windows captured'
} catch { throw }
Write-Output "Native wrist category while General was visible = $general. Native wrist category while Voice was visible = $voice. TTR stock category IDs are 0, 1 and 2. DATA = 2."
Assert-Equal ($general -ge 0 -and $general -notin 0,1,2) $true 'FILTHY owns a native category distinct from all three stock categories'
Assert-Equal $voice $general 'Voice retains the same native FILTHY category'

Send-XR 'stick r 0 -.74'; Start-Sleep -Milliseconds 270; Send-XR 'stick r center'
Send-XR 'btn b press 160'; Start-Sleep -Milliseconds 360
Assert-Equal (Read-WornCategory) 3 'Navigating and pressing Back stays in FILTHY'
Send-XR @('hand l to grip -.37 .60 -.08 0 0 0 300','head to .04 1.11 .10 50 8 4 280','stick l 0 .90')
Start-Sleep -Milliseconds 1000; Send-XR 'stick l center'
Send-XR @('head to 0 1.11 0 8 -29 0 450','hand l to grip -.07 .97 -.45 -12 47 152 500')
Start-Sleep -Milliseconds 850
Assert-Equal (Read-WornCategory) 3 'Lowering the wrist, walking and raising it keeps FILTHY'
# Bring the pointing hand back to the normal tab position after the camera pose.
Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 450'
Start-Sleep -Milliseconds 600
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 350
Grip
Assert-Equal (Read-WornCategory) 1 'Deliberate category gesture from FILTHY opens native STATS'
Grip
Assert-Equal (Read-WornCategory) 0 'Next stock gesture opens native ITEMS'
Grip
Assert-Equal (Read-WornCategory) 2 'Next stock gesture opens native DATA'
Grip
Send-XR 'trigger r 0'
Assert-Equal (Read-WornCategory) 3 'Fourth gesture reopens FILTHY'
