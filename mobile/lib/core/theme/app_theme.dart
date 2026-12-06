import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppTheme {
  // Calm soft greens and warm neutrals with AA contrast
  static const Color primaryGreen = Color(0xFF1E6B4F);
  static const Color softSage = Color(0xFFE7F1EC);
  static const Color warmCream = Color(0xFFF7F9F7);
  static const Color inkDark = Color(0xFF18241E);
  static const Color mutedSlate = Color(0xFF4C5F55);
  static const Color accentGold = Color(0xFFB38B3F);

  static ThemeData lightTheme() {
    final scheme = ColorScheme.fromSeed(
      seedColor: primaryGreen,
      primary: primaryGreen,
      secondary: accentGold,
      surface: Colors.white,
      brightness: Brightness.light,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: warmCream,
      appBarTheme: const AppBarTheme(
        backgroundColor: warmCream,
        foregroundColor: inkDark,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: Color(0xFFDCE7E0)),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFFC5D6CC)),
        ),
      ),
    );
  }

  static ThemeData darkTheme() {
    final scheme = ColorScheme.fromSeed(
      seedColor: primaryGreen,
      primary: const Color(0xFF66C29B),
      secondary: const Color(0xFFD6B56A),
      surface: const Color(0xFF16211C),
      brightness: Brightness.dark,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: const Color(0xFF0E1713),
      cardTheme: CardThemeData(
        color: const Color(0xFF16211C),
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: Color(0xFF283B32)),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
    );
  }

  static TextStyle arabicTextStyle(
    BuildContext context, {
    String fontChoice = 'Amiri',
    double fontSize = 22,
  }) {
    final baseColor = Theme.of(context).colorScheme.onSurface;
    try {
      switch (fontChoice) {
        case 'Scheherazade New':
          return GoogleFonts.scheherazadeNew(fontSize: fontSize + 2, height: 1.9, color: baseColor);
        case 'Noto Naskh Arabic':
          return GoogleFonts.notoNaskhArabic(fontSize: fontSize, height: 1.85, color: baseColor);
        default:
          return GoogleFonts.amiri(fontSize: fontSize, height: 1.9, color: baseColor);
      }
    } catch (_) {
      return TextStyle(fontSize: fontSize, height: 1.85, color: baseColor);
    }
  }
}
