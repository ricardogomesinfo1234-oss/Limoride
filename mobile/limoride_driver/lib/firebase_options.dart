// File ida ne'e TROKA automatiku bainhira hala'o `flutterfire configure` (haree mobile/README.md).
// Seidauk konfigura Firebase: aplikasaun la'o nafatin, maibé notifikasaun la tama.
import 'package:firebase_core/firebase_core.dart';

class DefaultFirebaseOptions {
  static FirebaseOptions get currentPlatform =>
      throw UnsupportedError('Firebase seidauk konfigura: hala\'o "flutterfire configure".');
}
