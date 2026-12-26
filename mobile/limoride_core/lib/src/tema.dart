import 'package:flutter/material.dart';

import 'konfig.dart';

/// Tema LIMORIDE: navy (logo) + laranja (aksen), Material 3, butaun boot (fasil toka iha telemovel).
/// [nakukun] = modu nakukun (dark mode): fundu nakukun, testu naroman, header navy nakukun liu.
ThemeData temaLimoride({bool nakukun = false}) {
  final eskema = nakukun
      ? ColorScheme.fromSeed(
          seedColor: Kor.navy,
          brightness: Brightness.dark,
          primary: const Color(0xFFAAB0FF),
          onPrimary: const Color(0xFF10123A),
          secondary: Kor.laranja,
          surface: const Color(0xFF181B2A),
        )
      : ColorScheme.fromSeed(
          seedColor: Kor.navy,
          primary: Kor.navy,
          secondary: Kor.laranja,
          surface: Colors.white,
        );
  return ThemeData(
    useMaterial3: true,
    brightness: nakukun ? Brightness.dark : Brightness.light,
    colorScheme: eskema,
    scaffoldBackgroundColor: nakukun ? const Color(0xFF10121C) : const Color(0xFFF4F6FB),
    appBarTheme: AppBarTheme(
      backgroundColor: nakukun ? const Color(0xFF16163F) : Kor.navy,
      foregroundColor: Colors.white,
      centerTitle: false,
      elevation: 0,
      titleTextStyle: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: Colors.white),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: nakukun ? const Color(0xFF2A2A7C) : Kor.navy,
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(52),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: nakukun ? const Color(0xFFAAB0FF) : Kor.navy,
        minimumSize: const Size.fromHeight(50),
        side: BorderSide(color: nakukun ? const Color(0xFF5A5FC8) : Kor.navy, width: 1.4),
        textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: nakukun ? const Color(0xFF1F2336) : Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
  );
}
