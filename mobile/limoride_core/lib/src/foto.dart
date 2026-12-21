import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import 'konfig.dart';
import 'lian.dart';

/// Hili foto: kamera ka galeria. Return dalan file (maks 1280px) ka null (kansela).
Future<String?> hiliFoto(BuildContext context, {required String titulu}) async {
  final fonte = await showModalBottomSheet<ImageSource>(
    context: context,
    builder: (ctx) => SafeArea(
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Text(titulu, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
        ),
        ListTile(
          leading: const Icon(Icons.photo_camera, color: Kor.navy),
          title: Text(t('foto_driver_kamera', 'Foti ho kamera')),
          onTap: () => Navigator.pop(ctx, ImageSource.camera),
        ),
        ListTile(
          leading: const Icon(Icons.photo_library, color: Kor.navy),
          title: Text(t('chat_galeria', 'Hili foto husi galeria')),
          onTap: () => Navigator.pop(ctx, ImageSource.gallery),
        ),
        const SizedBox(height: 8),
      ]),
    ),
  );
  if (fonte == null) return null;
  final foto = await ImagePicker().pickImage(
      source: fonte, maxWidth: 1280, maxHeight: 1280, imageQuality: 85, preferredCameraDevice: CameraDevice.front);
  return foto?.path;
}
