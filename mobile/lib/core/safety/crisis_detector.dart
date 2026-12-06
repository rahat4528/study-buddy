/// Bilingual (English + Bengali + Banglish) crisis signal detector
/// and direct Islamic student guidance matcher.
class CrisisDetector {
  static final List<RegExp> _englishPatterns = [
    RegExp(r'\bkill\s+myself\b', caseSensitive: false),
    RegExp(r'\bend\s+my\s+life\b', caseSensitive: false),
    RegExp(r'\bwant\s+to\s+die\b', caseSensitive: false),
    RegExp(r"\bdon'?t\s+want\s+to\s+live\b", caseSensitive: false),
    RegExp(r'\bno\s+point\s+in\s+living\b', caseSensitive: false),
    RegExp(r'\bno\s+reason\s+to\s+live\b', caseSensitive: false),
    RegExp(r'\bsuicid(e|al)\b', caseSensitive: false),
    RegExp(r'\bself[- ]?harm\b', caseSensitive: false),
    RegExp(r'\bhurt\s+myself\b', caseSensitive: false),
    RegExp(r'\bcut\s+myself\b', caseSensitive: false),
    RegExp(r'\bbetter\s+off\s+dead\b', caseSensitive: false),
  ];

  static const List<String> _bengaliPhrases = [
    'আত্মহত্যা',
    'মরে যেতে চাই',
    'মরতে চাই',
    'বেঁচে থেকে লাভ নেই',
    'বাঁচার ইচ্ছা নেই',
    'নিজেকে শেষ',
    'নিজেকে আঘাত',
    'জীবন শেষ',
    'আর বেঁচে থাকতে চাই না',
    'more jete chai',
    'morte chai',
    'beche theke lav nei',
    'nijeke shesh',
    'atmahatya',
    'bachar iccha nei',
  ];

  static bool containsCrisisSignal(String text) {
    final trimmed = text.trim();
    if (trimmed.isEmpty) return false;
    final lower = trimmed.toLowerCase();
    for (final re in _englishPatterns) {
      if (re.hasMatch(lower)) return true;
    }
    for (final phrase in _bengaliPhrases) {
      if (trimmed.contains(phrase) || lower.contains(phrase)) return true;
    }
    return false;
  }

  static String detectLanguage(String text) {
    if (RegExp(r'[\u0980-\u09FF]').hasMatch(text)) return 'bn';
    final lower = text.toLowerCase();
    const banglish = ['amar', 'ami ', 'porashona', 'porikkha', 'mon kharap', 'kosto', 'more jete', 'ki korbo'];
    if (banglish.any(lower.contains)) return 'bn';
    return 'en';
  }

  static String inferTopic(String text) {
    final lower = text.toLowerCase();
    if (lower.contains('fail') || lower.contains('cgpa') || lower.contains('retake') || lower.contains('খারাপ রেজাল্ট')) {
      return 'failure_and_retry';
    }
    if (lower.contains('lazy') || lower.contains('procrastinat') || lower.contains('আলস্য')) {
      return 'hard_work';
    }
    if (lower.contains('time') || lower.contains('tomorrow') || lower.contains('deadline') || lower.contains('সময়')) {
      return 'time_management';
    }
    if (lower.contains('anx') || lower.contains('panic') || lower.contains('stress') || lower.contains('ভয়') || lower.contains('টেনশন')) {
      return 'anxiety_and_worry';
    }
    if (lower.contains('parent') || lower.contains('family') || lower.contains('মা') || lower.contains('বাবা')) {
      return 'parents_and_family';
    }
    return 'tawakkul';
  }

  /// Short, direct, easy-word Islamic guidance matching English or Bengali.
  static ({String reply, List<String> steps}) buildDirectGuidance({
    required String topic,
    required String language,
    int? hoursUntilExam,
  }) {
    if (language == 'bn') {
      const replies = {
        'anxiety_and_worry': 'ভয় পাবেন না। আল্লাহ আপনার সাথে আছেন। এখনই ওযু করে নিচের দোয়াটি পড়ুন এবং শুধু একটি ছোট টপিক শুরু করুন।',
        'failure_and_retry': 'একটি খারাপ পরীক্ষা আপনার মূল্য কমায় না। চেষ্টা আপনার হাতে, ফলাফল আল্লাহর হাতে। ইস্তিগফার করে নতুন নিয়তে আবার শুরু করুন।',
        'hard_work': 'অলসতা কাটাতে বিসমিল্লাহ বলে ২৫ মিনিটের টাইমার দিন। আল্লাহ নিয়মিত অল্প আমলও ভালোবাসেন।',
        'time_management': 'সময় কম হলে সব পড়ার চেষ্টা করবেন না। বিসমিল্লাহ বলে গুরুত্বপূর্ণ প্রশ্নগুলো আগে শেষ করুন।',
        'parents_and_family': 'মা-বাবার জন্য দোয়া করুন এবং মন শান্ত রাখুন। আপনার সৎ চেষ্টা আল্লাহ দেখছেন।',
        'tawakkul': 'আপনার কাজ হলো সৎ নিয়তে চেষ্টা করা, আর ফলাফল আল্লাহর হাতে। শান্ত থাকুন এবং এখনই এক পৃষ্ঠা শুরু করুন।',
      };
      return (
        reply: replies[topic] ?? replies['tawakkul']!,
        steps: const [
          'ওযু করে ২ মিনিট গভীর শ্বাস নিন এবং বিসমিল্লাহ বলুন।',
          'ফোন দূরে রেখে শুধু ১টি গুরুত্বপূর্ণ টপিক নিন।',
          '২৫ মিনিট মনোযোগ দিয়ে পড়ে নামাজ বা বিশ্রাম নিন।',
        ],
      );
    }

    final urgent = (hoursUntilExam != null && hoursUntilExam <= 12)
        ? 'Your exam is very close, so keep it simple. '
        : '';
    final replies = {
      'anxiety_and_worry': '${urgent}Take a breath. Allah does not burden you beyond what you can bear. Make wudu, read the dua below, and study one small topic right now.',
      'failure_and_retry': 'One bad grade does not define you. Your job is honest effort; the result belongs to Allah. Make istighfar and start fresh with clear niyyah.',
      'hard_work': 'Beat procrastination by starting small: say Bismillah and do just 25 minutes on one topic. Allah loves steady, sincere effort.',
      'time_management': '${urgent}Do not try to read everything. Say Bismillah, focus only on high-priority past questions, and trust Allah with the rest.',
      'parents_and_family': 'Make dua for your parents and calm your heart. Do your best honestly — Allah sees your hard work.',
      'tawakkul': '${urgent}Do your part with sincere niyyah, and leave the result to Allah. Calm your heart with dhikr and start one small page now.',
    };
    return (
      reply: replies[topic] ?? replies['tawakkul']!,
      steps: const [
        'Make wudu or take 3 slow breaths, and say Bismillah.',
        'Put your phone away and pick just 1 key topic.',
        'Study for 25 focused minutes, then pause for prayer or water.',
      ],
    );
  }
}
