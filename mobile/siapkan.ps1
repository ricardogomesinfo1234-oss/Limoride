# Prepara aplikasaun Flutter rua (LIMORIDE Kliente no LIMORIDE Driver) iha Windows.
# Hala'o DALA IDA depois instala Flutter + Android Studio:
#   cd mobile
#   powershell -ExecutionPolicy Bypass -File .\siapkan.ps1
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    foreach ($app in @('limoride_kliente', 'limoride_driver')) {
        Write-Host "`n===== $app =====" -ForegroundColor Cyan
        Push-Location $app
        try {
            # Kria file plataforma (android/ios) ne'ebé seidauk iha. File LIMORIDE (manifest, MainActivity, nada) la troka.
            flutter create --org tl.limoride --project-name $app --platforms android,ios .
            if ($LASTEXITCODE -ne 0) { throw "flutter create falla ($app)" }

            # Firebase (notifikasaun) presiza Android minSdk 23
            foreach ($g in @('android/app/build.gradle.kts', 'android/app/build.gradle')) {
                if (Test-Path $g) {
                    $dalan = (Resolve-Path $g).Path
                    $teks = [IO.File]::ReadAllText($dalan) -replace 'flutter\.minSdkVersion', '23'
                    [IO.File]::WriteAllText($dalan, $teks)
                }
            }
            # Tes ezemplu husi 'flutter create' (la uza)
            if (Test-Path 'test/widget_test.dart') { Remove-Item 'test/widget_test.dart' }

            flutter pub get
            if ($LASTEXITCODE -ne 0) { throw "flutter pub get falla ($app)" }
            # Ikon aplikasaun = logo LIMORIDE
            dart run flutter_launcher_icons
        } finally {
            Pop-Location
        }
    }
    Write-Host "`nPRONTU. Tuir mai: flutterfire configure (haree README.md), depois 'flutter run'." -ForegroundColor Green
} finally {
    Pop-Location
}
