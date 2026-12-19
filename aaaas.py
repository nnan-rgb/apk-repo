import os
import subprocess
import time
import threading

print("تثبيت اللغة العربية")

os.system("sudo apt-get update")
os.system("sudo apt-get install -y fonts-noto")

print("🚀 بدء تثبيت البيئة...")
os.system(
    "apt-get update -qq && apt-get install -y -qq "
    "xfce4 xfce4-goodies x11vnc xserver-xorg-video-dummy "
    "dbus-x11 wget git build-essential"
)

print("🖥️ تثبيت noVNC...")
os.system(
    "git clone https://github.com/novnc/noVNC.git /opt/novnc 2>/dev/null && "
    "git clone https://github.com/novnc/websockify /opt/novnc/utils/websockify 2>/dev/null && "
    "ln -sf /opt/novnc/vnc.html /opt/novnc/index.html"
)

print("🌐 تثبيت Chrome...")
os.system(
    "wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add - 2>/dev/null && "
    "echo 'deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main' "
    "> /etc/apt/sources.list.d/google-chrome.list && "
    "apt-get update -qq && apt-get install -y -qq google-chrome-stable"
)

print("🛠️ إعداد التطبيقات لتعمل بصلاحيات الروت تلقائياً...")

# 1. إعداد المتغيرات البيئية لتطبيقات Electron (مثل محررات الأكواد)
os.environ["ELECTRON_EXTRA_ARGS"] = "--no-sandbox --disable-gpu --disable-dev-shm-usage"
os.system(
    'echo "export ELECTRON_EXTRA_ARGS=\\"--no-sandbox --disable-gpu --disable-dev-shm-usage\\"" >> ~/.bashrc'
)


# 2. دالة لإنشاء غلاف (Wrapper) للتطبيقات لكي تعمل دائماً بالإعدادات المطلوبة
def wrap_executable(executable_name):
    path = f"/usr/bin/{executable_name}"
    orig_path = f"{path}-orig"
    if os.path.exists(path) and not os.path.exists(orig_path):
        # إعادة تسمية الملف الأصلي
        os.rename(path, orig_path)
        # إنشاء السكربت الغلاف الذي يضيف الإعدادات تلقائياً
        with open(path, "w") as f:
            f.write(
                "#!/bin/bash\n"
                f'exec {orig_path} --no-sandbox --disable-gpu '
                '--disable-dev-shm-usage "$@"\n'
            )
        # إعطاء صلاحيات التشغيل للسكربت الجديد
        os.chmod(path, 0o755)


# تغليف متصفح كروم (حتى تعمل نوافذ تسجيل الدخول المنبثقة من المحررات بدون مشاكل)
wrap_executable("google-chrome")
wrap_executable("google-chrome-stable")

# إذا كان لديك تطبيقات أخرى مثبتة في /usr/bin وتريدها أن تعمل دائماً بهذه الإعدادات، يمكنك إضافتها هنا:
# wrap_executable("code")
# wrap_executable("antigravity")

# جعل جوجل كروم المتصفح الافتراضي للنظام
os.system("xdg-settings set default-web-browser google-chrome.desktop 2>/dev/null")

# تكوين Xorg مع أجهزة إدخال وهمية
print("⚙️ تهيئة Xorg...")
xorg_conf = """Section "Device"
    Identifier "DummyDevice"
    Driver "dummy"
EndSection

Section "Monitor"
    Identifier "DummyMonitor"
    HorizSync 28.0-80.0
    VertRefresh 43.0-60.0
    Modeline "1280x720" 74.48 1280 1336 1472 1664 720 721 724 746
    Option "PreferredMode" "1280x720"
EndSection

Section "Screen"
    Identifier "DummyScreen"
    Device "DummyDevice"
    Monitor "DummyMonitor"
    DefaultDepth 24
    SubSection "Display"
        Depth 24
        Modes "1280x720"
    EndSubSection
EndSection

Section "InputDevice"
    Identifier "VoidPointer"
    Driver "void"
EndSection

Section "InputDevice"
    Identifier "VoidKeyboard"
    Driver "void"
EndSection

Section "ServerLayout"
    Identifier "DummyLayout"
    Screen "DummyScreen"
    InputDevice "VoidPointer" "CorePointer"
    InputDevice "VoidKeyboard" "CoreKeyboard"
    Option "AllowEmptyInput" "off"
EndSection"""

with open("/etc/X11/xorg.conf", "w") as f:
    f.write(xorg_conf)

print("🔄 إيقاف العمليات السابقة...")
for p in ["Xorg", "x11vnc", "Xvfb", "startxfce4", "novnc"]:
    os.system(f"pkill {p} 2>/dev/null")
time.sleep(2)

print("🎬 تشغيل Xorg و XFCE4...")
subprocess.Popen(
    ["Xorg", ":0", "-config", "/etc/X11/xorg.conf", "-keeptty", "-novtswitch"]
)
time.sleep(5)
os.environ["DISPLAY"] = ":0"
subprocess.Popen(
    ["dbus-launch", "--exit-with-session"],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
subprocess.Popen(
    ["startxfce4"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
time.sleep(8)

print("🔌 تشغيل VNC و noVNC...")
subprocess.Popen(
    [
        "x11vnc",
        "-display",
        ":0",
        "-forever",
        "-shared",
        "-passwd",
        "123456",
        "-rfbport",
        "5900",
    ]
)
subprocess.Popen(
    [
        "/opt/novnc/utils/novnc_proxy",
        "--vnc",
        "localhost:5900",
        "--listen",
        "6080",
    ]
)

print("☁️ تشغيل Cloudflare...")
os.system(
    "wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/"
    "cloudflared-linux-amd64 -O cloudflared && chmod +x cloudflared"
)
process = subprocess.Popen(
    ["./cloudflared", "tunnel", "--url", "http://localhost:6080"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
)


def print_output(p):
    for line in iter(p.stdout.readline, ""):
        print(line.strip())


threading.Thread(target=print_output, args=(process,), daemon=True).start()
print(
    "\n✅ البيئة تعمل! ابحث عن الرابط (https://...trycloudflare.com) "
    "ثم أدخل كلمة المرور: 123456\n"
)

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n👋 تم الإيقاف.")