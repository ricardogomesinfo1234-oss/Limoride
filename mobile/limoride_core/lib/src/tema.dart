import 'package:flutter/material.dart';

import 'konfig.dart';

/// Tema LIMORIDE: navy (logo) + laranja (aksen), Material 3, butaun boot (fasil toka iha telemovel).
ThemeData temaLimoride() {
  final eskema = ColorScheme.fromSeed(
    seedColor: Kor.navy,
    primary: Kor.navy,
    secondary: Kor.laranja,
    surface: Colors.white,
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: eskema,
    scaffoldBackgroundColor: Kor.fundu,
    appBarTheme: const AppBarTheme(
      backgroundColor: Kor.navy,
      foregroundColor: Colors.white,
      centerTitle: false,
      elevation: 0,
      titleTextStyle: TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: Colors.white),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: Kor.navy,
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(52),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: Kor.navy,
        minimumSize: const Size.fromHeight(50),
        side: const BorderSide(color: Kor.navy, width: 1.4),
        textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
  );
}
