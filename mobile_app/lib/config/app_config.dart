
import 'dart:io' show Platform;
import 'package:flutter/foundation.dart';

class AppConfig {
  static const String _configuredBaseUrl =
      String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  static String get apiBaseUrl {
    if (_configuredBaseUrl.isNotEmpty) {
      return _configuredBaseUrl;
    }

    // Flutter Web / Admin panel
    if (kIsWeb) {
      return 'http://127.0.0.1:5000';
    }

    // Android mobile application
    if (Platform.isAndroid) {
      return 'http://172.17.168.244:5000';
    }

    return 'http://127.0.0.1:5000';
  }

  static String resolveImageUrl(String path) {
    if (path.isEmpty) return '';

    if (path.startsWith('http://') ||
        path.startsWith('https://')) {
      return path;
    }

    return '$apiBaseUrl$path';
  }
}
