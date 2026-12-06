import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';

/// Client-side AES-256-GCM encryption for opt-in cloud sync (Rule 7).
/// Server only receives opaque ciphertext, nonce, and salt—never plaintext.
class SyncCrypto {
  static final AesGcm _aesGcm = AesGcm.with256bits();
  static final Pbkdf2 _pbkdf2 = Pbkdf2(
    macAlgorithm: Hmac.sha256(),
    iterations: 100000,
    bits: 256,
  );

  static Future<SecretKey> deriveSyncKey({
    required Uint8List deviceKeyBytes,
    required List<int> salt,
    String passphrase = '',
  }) async {
    if (passphrase.trim().isEmpty) {
      return SecretKey(deviceKeyBytes);
    }
    final combinedSecret = <int>[...deviceKeyBytes, ...utf8.encode(passphrase)];
    return _pbkdf2.deriveKey(
      secretKey: SecretKey(combinedSecret),
      nonce: salt,
    );
  }

  static Future<Map<String, dynamic>> encryptPayload({
    required Map<String, dynamic> data,
    required Uint8List deviceKeyBytes,
    String passphrase = '',
  }) async {
    final rnd = Random.secure();
    final salt = List<int>.generate(16, (_) => rnd.nextInt(256));
    final nonce = List<int>.generate(12, (_) => rnd.nextInt(256));
    final key = await deriveSyncKey(
      deviceKeyBytes: deviceKeyBytes,
      salt: salt,
      passphrase: passphrase,
    );
    final plaintext = utf8.encode(jsonEncode(data));
    final box = await _aesGcm.encrypt(plaintext, secretKey: key, nonce: nonce);
    final combinedCipherAndMac = <int>[...box.cipherText, ...box.mac.bytes];

    return {
      'alg': 'AES-256-GCM',
      'nonce_b64': base64Encode(nonce),
      'salt_b64': base64Encode(salt),
      'ciphertext_b64': base64Encode(combinedCipherAndMac),
      'client_version': 1,
    };
  }

  static Future<Map<String, dynamic>> decryptPayload({
    required Map<String, dynamic> blob,
    required Uint8List deviceKeyBytes,
    String passphrase = '',
  }) async {
    final nonce = base64Decode(blob['nonce_b64'] as String);
    final salt = base64Decode((blob['salt_b64'] as String?) ?? '');
    final combined = base64Decode(blob['ciphertext_b64'] as String);
    if (combined.length < 16) {
      throw const FormatException('Invalid AES-GCM ciphertext');
    }
    final cipherText = combined.sublist(0, combined.length - 16);
    final mac = Mac(combined.sublist(combined.length - 16));

    final key = await deriveSyncKey(
      deviceKeyBytes: deviceKeyBytes,
      salt: salt,
      passphrase: passphrase,
    );
    final clearBytes = await _aesGcm.decrypt(
      SecretBox(cipherText, nonce: nonce, mac: mac),
      secretKey: key,
    );
    return jsonDecode(utf8.decode(clearBytes)) as Map<String, dynamic>;
  }
}
