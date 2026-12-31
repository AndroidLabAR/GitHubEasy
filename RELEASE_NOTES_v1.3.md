# مثبّت أبو سعد v1.3 — أول إصدار عام

رابط GitHub واحد. يثبّت على طول، ويعطيك الزبدة.

## الجديد
- الوضع التلقائي هو الافتراضي: تعطيه الرابط، فينزّل المشروع، يختصر لك وش هو وكيف يشتغل،
  يثبّت كل شيء بموافقة وحدة (حتى الأدوات الناقصة من Termux)، يتحقق، ويعرض التشغيل.
- الزبدة الكاملة بأوامر README تنحفظ في `ABU-SAAD-SUMMARY.md` داخل كل مشروع.
- بحث GitHub، فحص بدون تنزيل، فروع/وسوم محددة، إصدارات محددة، تحقق SHA-256، استئناف تنزيل.
- مستودعات خاصة عبر `GITHUB_TOKEN`، وإدارة مشاريعك: قائمة/تحديث/حذف.
- يدعم Python وNode وPHP وGo وRust وRuby وDart/Flutter وElixir وJava/Maven و.NET.
- 18 اختبارًا، وواجهة عربية/إنجليزية.

## التثبيت
```bash
pkg install python unzip ca-certificates
unzip abu_saad_installer_v1.3.zip
cd abu_saad_installer
python abu_saad.py --setup-arabic
python abu_saad.py https://github.com/psf/requests
```

جرّبه وقل لي وش ناقص: افتح Issue برابط المشروع اللي ما تثبّت معك.

تابع جديد المشروع على X: [@AndroidLabAR](https://x.com/AndroidLabAR)
