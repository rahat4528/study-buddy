import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';
import 'dart:io';

/// Renders a clean, attribution-preserving Islamic reminder card as a PNG image for sharing.
Future<void> showShareAsImageDialog({
  required BuildContext context,
  required String title,
  required String arabicText,
  required String translationText,
  required String reference,
}) async {
  final boundaryKey = GlobalKey();

  await showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text(title),
      content: SingleChildScrollView(
        child: RepaintBoundary(
          key: boundaryKey,
          child: Container(
            width: 320,
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFF1E6B4F), Color(0xFF124532)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(18),
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  arabicText,
                  textDirection: TextDirection.rtl,
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.white, fontSize: 20, height: 1.8),
                ),
                const SizedBox(height: 14),
                Text(
                  translationText,
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Color(0xFFE7F1EC), fontSize: 13.5, height: 1.5),
                ),
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    reference,
                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600, fontSize: 12),
                  ),
                ),
                const SizedBox(height: 10),
                const Text(
                  'Study Buddy • Verified Source',
                  style: TextStyle(color: Color(0xFFBBD7C9), fontSize: 10.5),
                ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Close')),
        FilledButton.icon(
          icon: const Icon(Icons.share),
          label: const Text('Share Image'),
          onPressed: () async {
            try {
              final boundary = boundaryKey.currentContext?.findRenderObject() as RenderRepaintBoundary?;
              if (boundary != null) {
                final image = await boundary.toImage(pixelRatio: 2.5);
                final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
                if (byteData != null) {
                  final dir = await getTemporaryDirectory();
                  final file = File('${dir.path}/study_buddy_card.png');
                  await file.writeAsBytes(byteData.buffer.asUint8List());
                  await Share.shareXFiles([XFile(file.path)], text: '$translationText ($reference)');
                  return;
                }
              }
            } catch (_) {
              await Share.share('$arabicText\n\n$translationText\n— $reference');
            }
          },
        ),
      ],
    ),
  );
}
