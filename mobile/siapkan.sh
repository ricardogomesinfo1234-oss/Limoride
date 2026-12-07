#!/usr/bin/env bash
# Prepara aplikasaun Flutter rua (LIMORIDE Kliente no LIMORIDE Driver) iha macOS / Linux.
# iOS presiza macOS + Xcode. Hala'o DALA IDA:
#   cd mobile && bash siapkan.sh
set -e
cd "$(dirname "$0")"

for app in limoride_kliente limoride_driver; do
  echo ""
  echo "===== $app ====="
  (
    cd "$app"
    flutter create --org tl.limoride --project-name "$app" --platforms android,ios .

    # Firebase (notifikasaun) presiza Android minSdk 23
    for g in android/app/build.gradle.kts android/app/build.gradle; do
      if [ -f "$g" ]; then sed -i.bak 's/flutter\.minSdkVersion/23/' "$g" && rm -f "$g.bak"; fi
    done
    rm -f test/widget_test.dart

    flutter pub get
    dart run flutter_launcher_icons

    if [ "$(uname)" = "Darwin" ]; then
      P=ios/Runner/Info.plist
      PB=/usr/libexec/PlistBuddy
      set_teks() { $PB -c "Delete :$1" "$P" 2>/dev/null || true; $PB -c "Add :$1 string $2" "$P"; }
      if [ "$app" = "limoride_driver" ]; then NARAN="LIMORIDE Driver"; else NARAN="LIMORIDE"; fi
      set_teks CFBundleDisplayName "$NARAN"
      set_teks NSLocationWhenInUseUsageDescription "LIMORIDE uza ita-nia lokasaun atu hatudu driver besik no rota viajen."
      set_teks NSLocationAlwaysAndWhenInUseUsageDescription "LIMORIDE Driver haruka lokasaun bainhira Online atu kliente haree ita mai."
      set_teks NSCameraUsageDescription "Foti foto atu haruka iha chat."
      set_teks NSPhotoLibraryUsageDescription "Hili foto atu haruka iha chat."
      set_teks NSMicrophoneUsageDescription "Grava mensajem voz iha chat."
      $PB -c "Delete :UIBackgroundModes" "$P" 2>/dev/null || true
      $PB -c "Add :UIBackgroundModes array" "$P"
      $PB -c "Add :UIBackgroundModes:0 string remote-notification" "$P"
      $PB -c "Add :UIBackgroundModes:1 string fetch" "$P"
      if [ "$app" = "limoride_driver" ]; then
        $PB -c "Add :UIBackgroundModes:2 string location" "$P"
      fi
      # Firebase presiza iOS 13+
      if [ -f ios/Podfile ]; then
        sed -i '' "s/^# *platform :ios.*/platform :ios, '13.0'/" ios/Podfile
      fi
    fi
  )
done

echo ""
echo "PRONTU. Tuir mai: flutterfire configure (haree README.md), depois 'flutter run'."
