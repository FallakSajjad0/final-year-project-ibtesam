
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

    // Flutter Web: local dev talks to port 5000; deployed web uses same origin (HTTPS)
    if (kIsWeb) {
      final host = Uri.base.host;
      if (host == 'localhost' || host == '127.0.0.1') {
        return 'http://127.0.0.1:5000';
      }
      return '';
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
