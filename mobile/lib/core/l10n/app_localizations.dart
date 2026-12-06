import 'package:flutter/material.dart';

class AppLocalizations {
  AppLocalizations(this.locale);

  final Locale locale;

  static const supportedLocales = [
    Locale('en'),
    Locale('bn'),
    Locale('ar'),
    Locale('ur'),
  ];

  static bool isRtl(String langCode) => langCode == 'ar' || langCode == 'ur';

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations) ??
        AppLocalizations(const Locale('en'));
  }

  static const LocalizationsDelegate<AppLocalizations> delegate = _AppLocalizationsDelegate();

  static const Map<String, Map<String, String>> _strings = {
    'en': {
      'appTitle': 'Study Buddy',
      'subtitle': 'Exam Support for Muslim Students',
      'home': 'Home',
      'planner': 'Planner',
      'focus': 'Focus',
      'wellbeing': 'Wellbeing',
      'settings': 'Settings',
      'library': 'Islamic Library',
      'duas': 'Duas Hub',
      'journal': 'Private Journal',
      'safety': 'Crisis Support',
      'needSupportNow': 'Need support now?',
      'overwhelmedBtn': 'I Feel Overwhelmed',
      'dailyAyah': "Today's Ayah",
      'dailyHadith': "Today's Hadith",
      'dailyDua': "Today's Dua",
      'scholarNotice': 'For religious rulings, consult a qualified scholar.',
      'wellbeingDisclaimer': 'Study Buddy offers general wellbeing and study support, not medical diagnosis or therapy.',
      'whyIStudy': 'Why I Study & My Niyyah',
      'examCountdowns': 'Exam Countdowns',
      'noExams': 'No upcoming exams added yet.',
      'searchHint': 'Search Quran, Hadith, Duas, Articles...',
      'shareCard': 'Share Card',
      'favorite': 'Save',
      'generatePlan': 'Generate Prayer-Aware Plan',
      'recoverMissed': 'Recover Missed Gently',
      'ramadanMode': 'Ramadan Mode (Suhoor/Iftar/Taraweeh)',
      'startFocus': 'Start Focus',
      'pauseFocus': 'Pause',
      'resetFocus': 'Reset',
      'prayerAutoPause': 'Auto-pause for prayer times',
      'moodCheckin': '10-Second Mood Check-in',
      'breathing': 'Calm Breathing',
      'grounding': '5-4-3-2-1 Grounding',
      'dhikrCounter': 'Dhikr Counter',
      'checklists': 'Exam Checklists',
      'articles': 'Practical Advice',
      'exportData': 'Export My Data (JSON)',
      'deleteAccount': 'Delete All Data & Account',
      'crisisTitle': 'You Are Not Alone',
      'crisisSupportBtn': 'Crisis Support & Helplines',
    },
    'bn': {
      'appTitle': 'স্টাডি বাডি',
      'subtitle': 'মুসলিম শিক্ষার্থীদের পরীক্ষার সহায়তা',
      'home': 'হোম',
      'planner': 'প্ল্যানার',
      'focus': 'ফোকাস',
      'wellbeing': 'মানসিক যত্ন',
      'settings': 'সেটিংস',
      'library': 'ইসলামিক লাইব্রেরি',
      'duas': 'দোয়া হাব',
      'journal': 'গোপন জার্নাল',
      'safety': 'জরুরি সহায়তা',
      'needSupportNow': 'এখনই সাহায্য দরকার?',
      'overwhelmedBtn': 'আমার খুব চাপ লাগছে',
      'dailyAyah': 'আজকের আয়াত',
      'dailyHadith': 'আজকের হাদিস',
      'dailyDua': 'আজকের দোয়া',
      'scholarNotice': 'ধর্মীয় বিধানের জন্য যোগ্য আলেমের পরামর্শ নিন।',
      'wellbeingDisclaimer': 'স্টাডি বাডি শুধুমাত্র সাধারণ মানসিক ও পড়াশোনার সহায়তা দেয়, এটি চিকিৎসা বা থেরাপি নয়।',
      'whyIStudy': 'আমার নিয়ত ও পড়ার উদ্দেশ্য',
      'examCountdowns': 'পরীক্ষার কাউন্টডাউন',
      'noExams': 'এখনো কোনো পরীক্ষা যোগ করা হয়নি।',
      'searchHint': 'কুরআন, হাদিস, দোয়া খুঁজুন...',
      'shareCard': 'কার্ড শেয়ার',
      'favorite': 'সেভ',
      'generatePlan': 'নামাজ-সম্মত রুটিন তৈরি করুন',
      'recoverMissed': 'মিস হওয়া সেশন রিকভার',
      'ramadanMode': 'রমজান মোড (সেহরি/ইফতার/তারাবি)',
      'startFocus': 'ফোকাস শুরু',
      'pauseFocus': 'বিরতি',
      'resetFocus': 'রিসেট',
      'prayerAutoPause': 'নামাজের সময় স্বয়ংক্রিয় বিরতি',
      'moodCheckin': '১০ সেকেন্ডের মুড চেক-ইন',
      'breathing': 'শান্ত শ্বাস-প্রশ্বাস',
      'grounding': '৫-৪-৩-২-১ গ্রাউন্ডিং',
      'dhikrCounter': 'যিকির কাউন্টার',
      'checklists': 'পরীক্ষার চেকলিস্ট',
      'articles': 'ব্যবহারিক পরামর্শ',
      'exportData': 'আমার ডেটা এক্সপোর্ট (JSON)',
      'deleteAccount': 'সব ডেটা ও অ্যাকাউন্ট মুছুন',
      'crisisTitle': 'আপনি একা নন',
      'crisisSupportBtn': 'জরুরি সহায়তা ও হেল্পলাইন',
    },
    'ar': {
      'appTitle': 'رفيق الدراسة',
      'subtitle': 'دعم الاختبارات للطلاب المسلمين',
      'home': 'الرئيسية',
      'planner': 'الخطة',
      'focus': 'التركيز',
      'wellbeing': 'الطمأنينة',
      'settings': 'الإعدادات',
      'library': 'المكتبة الإسلامية',
      'duas': 'الأدعية',
      'journal': 'المذكرة الخاصة',
      'safety': 'الدعم العاجل',
      'needSupportNow': 'هل تحتاج مساعدة الآن؟',
      'overwhelmedBtn': 'أشعر بضغط شديد',
      'dailyAyah': 'آية اليوم',
      'dailyHadith': 'حديث اليوم',
      'dailyDua': 'دعاء اليوم',
      'scholarNotice': 'للأحكام الشرعية، يُرجى استشارة عالم مؤهل.',
      'wellbeingDisclaimer': 'يقدم التطبيق دعماً عاماً للدراسة والطمأنينة وليس تشخيصاً طبياً أو علاجاً.',
      'whyIStudy': 'نيتي وهدفي من الدراسة',
      'examCountdowns': 'العد التنازلي للاختبارات',
      'noExams': 'لم تتم إضافة اختبارات قادمة بعد.',
      'searchHint': 'ابحث في القرآن والحديث والأدعية...',
      'shareCard': 'مشاركة البطاقة',
      'favorite': 'حفظ',
      'generatePlan': 'إنشاء خطة مراعية للصلاة',
      'recoverMissed': 'تعويض الجلسات الفائتة',
      'ramadanMode': 'وضع رمضان',
      'startFocus': 'ابدأ التركيز',
      'pauseFocus': 'إيقاف مؤقت',
      'resetFocus': 'إعادة ضبط',
      'prayerAutoPause': 'إيقاف تلقائي وقت الصلاة',
      'moodCheckin': 'تسجيل الحالة النفسية',
      'breathing': 'تمارين التنفس',
      'grounding': 'تمرين التهدئة 5-4-3-2-1',
      'dhikrCounter': 'عداد الذكر',
      'checklists': 'قوائم الاختبار',
      'articles': 'نصائح عملية',
      'exportData': 'تصدير بياناتي',
      'deleteAccount': 'حذف الحساب والبيانات',
      'crisisTitle': 'لست وحدك',
      'crisisSupportBtn': 'الدعم العاجل وخطوط المساعدة',
    },
    'ur': {
      'appTitle': 'اسٹڈی بڈی',
      'subtitle': 'مسلمان طلباء کے لیے امتحانی معاونت',
      'home': 'ہوم',
      'planner': 'پلانر',
      'focus': 'فوکس',
      'wellbeing': 'سکون و صحت',
      'settings': 'ترتیبات',
      'library': 'اسلامی لائبریری',
      'duas': 'دعائیں',
      'journal': 'نجی ڈائری',
      'safety': 'ہنگامی مدد',
      'needSupportNow': 'کیا آپ کو ابھی مدد چاہیے؟',
      'overwhelmedBtn': 'مجھے بہت دباؤ محسوس ہو رہا ہے',
      'dailyAyah': 'آج کی آیت',
      'dailyHadith': 'آج کی حدیث',
      'dailyDua': 'آج کی دعا',
      'scholarNotice': 'شرعی مسائل کے لیے مستند عالمِ دین سے رجوع کریں۔',
      'wellbeingDisclaimer': 'یہ ایپ صرف مطالعہ اور ذہنی سکون کی مدد فراہم کرتی ہے، طبی علاج نہیں۔',
      'whyIStudy': 'میری نیت اور مقصد',
      'examCountdowns': 'امتحانات کا کاؤنٹ ڈاؤن',
      'noExams': 'ابھی کوئی امتحان شامل نہیں ہے۔',
      'searchHint': 'قرآن، حدیث اور دعائیں تلاش کریں...',
      'shareCard': 'شیئر کارڈ',
      'favorite': 'محفوظ کریں',
      'generatePlan': 'نماز کے مطابق پلان بنائیں',
      'recoverMissed': 'چھوٹے ہوئے سیشن بحال کریں',
      'ramadanMode': 'رمضان موڈ',
      'startFocus': 'فوکس شروع کریں',
      'pauseFocus': 'وقفہ',
      'resetFocus': 'ری سیٹ',
      'prayerAutoPause': 'نماز کے وقت خودکار وقفہ',
      'moodCheckin': '10 سیکنڈ موڈ چیک ان',
      'breathing': 'پرسکون سانس کی مشق',
      'grounding': '5-4-3-2-1 گراؤنڈنگ',
      'dhikrCounter': 'ذکر کاؤنٹر',
      'checklists': 'امتحانی چیک لسٹ',
      'articles': 'عملی مشورے',
      'exportData': 'میرا ڈیٹا ایکسپورٹ کریں',
      'deleteAccount': 'تمام ڈیٹا اور اکاؤنٹ حذف کریں',
      'crisisTitle': 'آپ اکیلے نہیں ہیں',
      'crisisSupportBtn': 'ہنگامی مدد اور ہیلپ لائن',
    },
  };

  String t(String key) {
    final map = _strings[locale.languageCode] ?? _strings['en']!;
    return map[key] ?? _strings['en']![key] ?? key;
  }
}

class _AppLocalizationsDelegate extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) => ['en', 'bn', 'ar', 'ur'].contains(locale.languageCode);

  @override
  Future<AppLocalizations> load(Locale locale) async => AppLocalizations(locale);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}
