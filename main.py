import os
import sqlite3
import datetime
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle, Ellipse, Line
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.widget import Widget

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def ar(t):
        return get_display(arabic_reshaper.reshape(t))
except Exception:
    def ar(t):
        return t

try:
    _here = os.path.dirname(os.path.abspath(__file__))
except Exception:
    _here = "."
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf"


def find_font():
    for d in (_here, os.path.expanduser("~"), "."):
        p = os.path.join(d, "amiri.ttf")
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            return p, True
    for d in (_here, os.path.expanduser("~")):
        try:
            import urllib.request
            data = urllib.request.urlopen(FONT_URL, timeout=20).read()
            if len(data) > 10000:
                p = os.path.join(d, "amiri.ttf")
                with open(p, "wb") as f:
                    f.write(data)
                return p, True
        except Exception:
            pass
    for p in ("/system/fonts/NotoNaskhArabic-Regular.ttf",
              "/system/fonts/NotoSansArabic-Regular.ttf",
              "/system/fonts/DroidSansArabic.ttf"):
        if os.path.exists(p):
            return p, False
    return None, False


ARF, HAS_LATIN = find_font()
FN = {"font_name": ARF} if ARF else {}
if ARF:
    LabelBase.register(name=DEFAULT_FONT, fn_regular=ARF, fn_bold=ARF)
TITLE = "MyClinic" if HAS_LATIN else "عيادتي"

G = (0.11, 0.5, 0.24, 1)
LG = (0.91, 0.97, 0.92, 1)
W = (1, 1, 1, 1)
DK = (0.1, 0.2, 0.12, 1)
RED = (0.8, 0.15, 0.15, 1)
Window.clearcolor = LG
DB = "clinic.db"
TIMES = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00"]


def q(sql, a=(), fetch=False):
    c = sqlite3.connect(DB)
    cur = c.execute(sql, a)
    r = cur.fetchall() if fetch else cur.lastrowid
    c.commit()
    c.close()
    return r


def init_db():
    q("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE, password TEXT, phone TEXT DEFAULT '',
        age TEXT DEFAULT '', gender TEXT DEFAULT '')""")
    q("""CREATE TABLE IF NOT EXISTS doctors(id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, specialty TEXT)""")
    q("""CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, doctor_id INTEGER, date TEXT, time TEXT,
        note TEXT DEFAULT '', status TEXT DEFAULT 'active')""")
    if not q("SELECT id FROM doctors", fetch=True):
        for n, s in [("د. أحمد علي", "أخصائي عام"), ("د. محمد حسن", "أخصائي قلب"),
                     ("د. سارة محمد", "أخصائية أطفال"), ("د. علي حسين", "أخصائي جلدية"),
                     ("د. زينب عبد الله", "أخصائية نسائية")]:
            q("INSERT INTO doctors(name, specialty) VALUES(?,?)", (n, s))


def dkey(d):
    return ar(f"{d[1]} - {d[2]}")


class ArOption(SpinnerOption):
    def __init__(self, **kw):
        super().__init__(**kw)
        if ARF:
            self.font_name = ARF


class Box(BoxLayout):
    def __init__(self, bg=None, radius=12, **kw):
        super().__init__(**kw)
        if bg:
            with self.canvas.before:
                Color(*bg)
                self.r = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(radius)])
            self.bind(pos=self.u, size=self.u)

    def u(self, *a):
        self.r.pos = self.pos
        self.r.size = self.size


class Check(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self.d, size=self.d)

    def d(self, *a):
        self.canvas.clear()
        x, y = self.center
        r = min(self.size) / 2
        with self.canvas:
            Color(*G)
            Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r))
            Color(*W)
            Line(points=[x - r * .4, y, x - r * .1, y - r * .3, x + r * .45, y + r * .3], width=dp(4))


def lab(t, size=16, color=DK, h=None, raw=False):
    l = Label(text=t if raw else ar(t), color=color, font_size=sp(size), **FN)
    if h:
        l.size_hint_y = None
        l.height = dp(h)
    return l


def btn(t, cb, bg=G, color=W, h=50, raw=False):
    b = Button(text=t if raw else ar(t), background_normal="", background_down="",
               background_color=bg, color=color, font_size=sp(16),
               size_hint_y=None, height=dp(h), **FN)
    b.bind(on_release=lambda *a: cb())
    return b


def field(hint, text="", **kw):
    return TextInput(hint_text=ar(hint), text=text, multiline=False, size_hint_y=None,
                     height=dp(46), font_size=sp(16), halign="right",
                     padding=[dp(10), dp(12)], **FN, **kw)


def spin(text, values):
    return Spinner(text=text, values=values, size_hint_y=None, height=dp(46),
                   font_size=sp(16), background_normal="", background_color=W, color=DK,
                   option_cls=ArOption, **FN)


def col(*ws):
    b = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
    for w in ws:
        b.add_widget(w)
    return b


def scroll(box):
    box.size_hint_y = None
    box.bind(minimum_height=box.setter("height"))
    s = ScrollView()
    s.add_widget(box)
    return s


def page(title, body, back=None):
    root = BoxLayout(orientation="vertical")
    bar = Box(bg=G, radius=0, size_hint_y=None, height=dp(56), padding=dp(6))
    if back:
        bb = Button(text="<", size_hint_x=None, width=dp(48), background_normal="",
                    background_color=(0, 0, 0, 0), color=W, font_size=sp(24))
        bb.bind(on_release=lambda *a: App.get_running_app().go(back))
        bar.add_widget(bb)
    bar.add_widget(lab(title, 20, W))
    if back:
        bar.add_widget(Widget(size_hint_x=None, width=dp(48)))
    root.add_widget(bar)
    root.add_widget(body)
    return root


class Page(Screen):
    title = ""
    back = "home"

    def draw(self):
        return Widget()

    def on_pre_enter(self, *a):
        self.clear_widgets()
        self.add_widget(page(self.title, self.draw(), self.back))


class Splash(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = Box(bg=G, radius=0, orientation="vertical", padding=dp(30))
        b.add_widget(lab(TITLE, 40, W))
        if HAS_LATIN:
            b.add_widget(lab("Your Health, Our Priority", 16, W))
        b.add_widget(lab("جاري التحميل...", 14, W))
        self.add_widget(b)

    def on_enter(self, *a):
        Clock.schedule_once(lambda dt: App.get_running_app().go("login"), 1.5)


class Login(Page):
    title = TITLE
    back = None

    def draw(self):
        app = App.get_running_app()
        n = field("اسم المستخدم")
        p = field("كلمة المرور", password=True)
        m = lab("", 14, RED, 30)

        def login():
            r = q("SELECT id FROM users WHERE name=? AND password=?", (n.text, p.text), True)
            if r:
                app.user = r[0][0]
                app.go("home")
            else:
                m.text = ar("بيانات غير صحيحة")

        def reg():
            if not n.text or not p.text:
                m.text = ar("عبّي الحقول")
                return
            try:
                q("INSERT INTO users(name, password) VALUES(?,?)", (n.text, p.text))
                m.text = ar("تم إنشاء الحساب، سجّل دخول")
            except sqlite3.IntegrityError:
                m.text = ar("الاسم مستخدم")

        return scroll(col(lab("تسجيل الدخول", 24, G, 60), n, p, m,
                          btn("دخول", login), btn("إنشاء حساب", reg, bg=W, color=G)))


class Home(Page):
    title = TITLE
    back = None

    def draw(self):
        app = App.get_running_app()
        card = Box(bg=W, orientation="vertical", size_hint_y=None, height=dp(100), padding=dp(10))
        card.add_widget(lab("مرحباً بك في عيادتنا الطبية", 18))
        card.add_widget(lab("صحتك تهمنا دائماً", 15, G))

        def go(n):
            app.sel_doc = None
            app.go(n)

        items = [("حجز موعد طبي", "book"), ("البحث عن الأطباء", "docs"), ("مواعيدي", "my"),
                 ("ملفي الشخصي", "prof"), ("الإعدادات", "set")]
        ws = [card] + [btn(t, lambda n=n: go(n), bg=W, color=DK, h=56) for t, n in items]
        return scroll(col(*ws))


class Book(Page):
    title = "حجز موعد طبي"

    def draw(self):
        app = App.get_running_app()
        docs = q("SELECT id, name, specialty FROM doctors", fetch=True)
        ids = {dkey(d): d for d in docs}
        p1, p2, p3 = ar("اختر الطبيب"), ar("اختر التاريخ"), ar("اختر الوقت")
        today = datetime.date.today()
        dates = [(today + datetime.timedelta(days=i)).isoformat() for i in range(1, 8)]
        d = spin(app.sel_doc or p1, list(ids))
        dt = spin(p2, dates)
        tm = spin(p3, TIMES)
        note = field("ملاحظات (اختيارية)")
        m = lab("", 14, RED, 30)

        def ok():
            if d.text not in ids or dt.text == p2 or tm.text == p3:
                m.text = ar("اختر الطبيب والتاريخ والوقت")
                return
            doc = ids[d.text]
            if q("SELECT id FROM appointments WHERE doctor_id=? AND date=? AND time=? "
                 "AND status='active'", (doc[0], dt.text, tm.text), True):
                m.text = ar("الموعد محجوز، اختر وقت ثاني")
                return
            aid = q("INSERT INTO appointments(user_id, doctor_id, date, time, note) "
                    "VALUES(?,?,?,?,?)", (app.user, doc[0], dt.text, tm.text, note.text))
            app.last = (aid, dt.text, tm.text, doc[1])
            app.sel_doc = None
            app.go("ok")

        return scroll(col(d, dt, tm, note, m, btn("تأكيد الحجز", ok)))


class Done(Page):
    title = "تم الحجز"
    back = None

    def draw(self):
        app = App.get_running_app()
        a = app.last
        ac = AnchorLayout(size_hint_y=None, height=dp(140))
        ac.add_widget(Check(size_hint=(None, None), size=(dp(110), dp(110))))
        card = Box(bg=W, orientation="vertical", size_hint_y=None, height=dp(120), padding=dp(10))
        for t in (f"التاريخ: {a[1]}", f"الوقت: {a[2]}", f"الطبيب: {a[3]}"):
            card.add_widget(lab(t, 15))
        return scroll(col(ac, lab("تم حجز الموعد بنجاح!", 22, G, 40),
                          lab(f"رقم الموعد: {a[0]}", 16, DK, 30), card,
                          btn("العودة للرئيسية", lambda: app.go("home"))))


class Docs(Page):
    title = "الأطباء المتوفرون"

    def draw(self):
        app = App.get_running_app()
        docs = q("SELECT id, name, specialty FROM doctors", fetch=True)
        s = field("البحث عن طبيب...")
        g = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        g.bind(minimum_height=g.setter("height"))

        def pick(d):
            app.sel_doc = dkey(d)
            app.go("book")

        def fill(*a):
            g.clear_widgets()
            for d in docs:
                if s.text in d[1] or s.text in d[2]:
                    g.add_widget(btn(ar(d[1]) + "\n" + ar(d[2]), lambda d=d: pick(d),
                                     bg=W, color=DK, h=64, raw=True))

        s.bind(text=fill)
        fill()
        sv = ScrollView()
        sv.add_widget(g)
        return col(s, sv)


class My(Page):
    title = "مواعيدي"

    def draw(self):
        app = App.get_running_app()
        today = datetime.date.today().isoformat()
        cond = {"up": "a.status='active' AND a.date>=?",
                "past": "a.status='active' AND a.date<?",
                "cx": "a.status='cancelled' AND ? IS NOT NULL"}[app.tab]
        rows = q("SELECT a.id, d.name, a.date, a.time FROM appointments a "
                 "JOIN doctors d ON a.doctor_id=d.id WHERE a.user_id=? AND " + cond +
                 " ORDER BY a.date, a.time", (app.user, today), True)

        def set_tab(k):
            app.tab = k
            self.on_pre_enter()

        def cancel(i):
            q("UPDATE appointments SET status='cancelled' WHERE id=?", (i,))
            self.on_pre_enter()

        tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        for k, t in (("cx", "الملغاة"), ("past", "السابقة"), ("up", "القادمة")):
            on = app.tab == k
            tabs.add_widget(btn(t, lambda k=k: set_tab(k), bg=G if on else W,
                                color=W if on else G, h=44))
        g = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        g.bind(minimum_height=g.setter("height"))
        if not rows:
            g.add_widget(lab("لا توجد مواعيد", 16, DK, 60))
        for r in rows:
            h = 130 if app.tab == "up" else 80
            row = Box(bg=W, orientation="vertical", size_hint_y=None, height=dp(h), padding=dp(8))
            row.add_widget(lab(r[1], 16))
            row.add_widget(lab(f"{r[2]}   {r[3]}", 15, G))
            if app.tab == "up":
                row.add_widget(btn("إلغاء الموعد", lambda i=r[0]: cancel(i),
                                   bg=(1, .93, .93, 1), color=RED, h=36))
            g.add_widget(row)
        sv = ScrollView()
        sv.add_widget(g)
        return col(tabs, sv)


class Prof(Page):
    title = "ملفي الشخصي"

    def draw(self):
        app = App.get_running_app()
        u = q("SELECT name, phone, age, gender FROM users WHERE id=?", (app.user,), True)[0]
        ph = field("رقم الهاتف", u[1], input_filter="int")
        ag = field("العمر", u[2], input_filter="int")
        gm, gf = ar("ذكر"), ar("أنثى")
        gd = spin(gm if u[3] == "ذكر" else gf if u[3] == "أنثى" else ar("الجنس"), [gm, gf])
        m = lab("", 14, G, 30)

        def save():
            g = "ذكر" if gd.text == gm else "أنثى" if gd.text == gf else ""
            q("UPDATE users SET phone=?, age=?, gender=? WHERE id=?", (ph.text, ag.text, g, app.user))
            m.text = ar("تم الحفظ")

        return scroll(col(lab("الاسم: " + u[0], 18, DK, 40), ph, ag, gd, m,
                          btn("حفظ التغييرات", save)))


class Sett(Page):
    title = "الإعدادات"

    def draw(self):
        app = App.get_running_app()

        def out():
            app.user = None
            app.go("login")

        return scroll(col(lab(TITLE, 26, G, 50), lab("معاً نحو صحة أفضل", 16, DK, 30),
                          lab("مشروع حجز المواعيد الطبية", 14, DK, 30),
                          btn("تسجيل الخروج", out, bg=RED)))


class ClinicApp(App):
    user = None
    sel_doc = None
    tab = "up"
    last = None

    def go(self, n):
        self.sm.current = n

    def build(self):
        global DB
        DB = os.path.join(self.user_data_dir, "clinic.db")
        init_db()
        self.sm = ScreenManager()
        for cls, n in [(Splash, "splash"), (Login, "login"), (Home, "home"), (Book, "book"),
                       (Done, "ok"), (Docs, "docs"), (My, "my"), (Prof, "prof"), (Sett, "set")]:
            self.sm.add_widget(cls(name=n))
        return self.sm


ClinicApp().run()
