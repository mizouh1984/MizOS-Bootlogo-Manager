# MizOS Bootlogo Manager (Full-HD)

إضافة لإدارة وتغيير البوت لوجو على أجهزة **Enigma2** بواجهة **Full-HD (1920x1080)** مع دعم التصفح والتحميل المباشر من **GitHub** والتحديث التلقائي (**OTA**).

![Version](https://img.shields.io/badge/Version-v1.2.3-blue)
![Enigma2](https://img.shields.io/badge/Enigma2-Full--HD%201920x1080-success)
![License](https://img.shields.io/badge/Repository-mizouh1984-purple)

---

## ✨ المميزات الرئيسية

- **واجهة Full-HD (1920x1080):** تصميم داكن حديث بأزرار سفلية واضحة وعالية التباين.
- **مكتبة GitHub السحابية المباشرة:** جلب وتحميل صور `.mvi` مباشرة من مستودع GitHub دون الحاجة لإعادة تثبيت البلوجن أو إصدار تحديث `.ipk` جديد عند إضافة صور.
- **دعم مستودع GitHub خاص للمستخدمين:** يمكن لأي مستخدم قراءة صوره الخاصة مباشرة بإضافة بيانات مستودعه داخل `/etc/enigma2/mizos_bootlogo.json`.
- **تحديث تلقائي متطور (OTA):**
  - نافذة تحديث مخصصة **`MizOSUpdateDialog`** بتصميم Full-HD تعرض الإصدار الحالي والجديد وقائمة التغييرات (`Changelog`) بوضوح تام.
  - ميزة **تجاوز الكاش (`Cache-Busting`)** لضمان ظهور أحدث إصدار فور نشره على GitHub.
- **دعم الصور المخصصة (USB / HDD / MMC):** فحص وتحويل صور `JPG` و `PNG` تلقائياً إلى صيغة `.mvi` (Full-HD) باستخدام `ffmpeg`.
- **أوضاع التشغيل:** دعم الوضع الثابت (`STATIC`) ووضع التبديل التلقائي (`ROTATING`).

---

## 🎮 أزرار التحكم (الريموت)

| الزر | الوظيفة |
| :--- | :--- |
| **OK / الأخضر (Green)** | تطبيق البوت لوجو / تحميل وتطبيق من GitHub / تحويل وتطبيق صورة |
| **الأحمر (Red)** | إغلاق الإضافة أو الرجوع للقائمة السابقة |
| **الأصفر (Yellow)** | التبديل بين الوضع الثابت (`STATIC`) ووضع التبديل (`ROTATING`) |
| **الأزرق (Blue)** | التنقل بين: `Local MVI` ← `GitHub Online` ← `USB/HDD Images` |
| **INFO / MENU** | التحقق من وجود تحديثات جديدة وتثبيتها تلقائياً |

---

## ⚙️ إعداد مستودع GitHub خاص (اختياري)

لإظهار صور البوت لوجو من حسابك الخاص في GitHub، عدّل ملف `/etc/enigma2/mizos_bootlogo.json` وأضف السطرين التاليين:

```json
{
  "mode": "STATIC",
  "active": "01_minimal_obsidian.mvi",
  "custom_repo": "username/repo-name",
  "custom_path": "path/to/bootlogos"
}
```

---

## 📥 التثبيت السريع (عبر Terminal SSH)

```bash
wget -O /tmp/mizos.ipk "https://github.com/mizouh1984/MizOS-Bootlogo-Manager/releases/download/v1.2.3/enigma2-plugin-extensions-mizos-bootlogo-manager_1.2.3_all.ipk" && opkg install --force-overwrite /tmp/mizos.ipk
```

---

## 📝 سجل التحديثات (Changelog)

### v1.2.3
- إصلاح ملف `plugin.py` ليحتوي على كود البلوجن الصافي بدلاً من السكربت المولّد، وحل خطأ `AttributeError`.

### v1.2.2
- إضافة ميزة **تجاوز الكاش (`Cache-Busting`)** في فحص التحديثات وجلب الصور من GitHub API.
- دمج نافذة التحديث المخصصة **`MizOSUpdateDialog`**.
- توحيد رسائل النظام باللغة الإنجليزية لتفادي انعكاس النصوص في واجهة Enigma2.

### v1.2.1
- تصميم وإضافة نافذة التحديث الجديدة `MizOSUpdateDialog` بواجهة Full-HD.

### v1.2.0
- ربط البلوجن مباشرة بواجهة **GitHub API** لتصفح وتحميل صور `.mvi` من المستودع.
- إضافة دعم مستودع GitHub خاص لأي مستخدم عبر ملف الإعدادات.

### v1.1.0
- واجهة **Full-HD (1920x1080)** بأزرار سفلية عالية التباين.
- زر تحديث تلقائي (**Auto Update**) عبر `INFO` أو `MENU`.
- إصلاح فحص الصور المخصصة (`JPG/PNG`) في **USB / HDD / MMC**.
- دعم الوضع الثابت (`STATIC`) ووضع التبديل التلقائي (`ROTATING`).