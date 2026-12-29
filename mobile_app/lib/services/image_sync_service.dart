import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import '../config/app_config.dart';

/// Throttled background image sync & disk cache manager.
/// Limits concurrent downloads (default: 6 workers) so loading 100+ product
/// pictures never floods the server with 100 simultaneous HTTP connections.
class ImageSyncService {
  ImageSyncService._();
  static final ImageSyncService instance = ImageSyncService._();

  static const int maxConcurrentDownloads = 6;
  Directory? _cacheDir;
  final Map<String, Future<File?>> _inFlight = {};

  Future<Directory> _getCacheDir() async {
    if (_cacheDir != null) return _cacheDir!;
    final temp = await getTemporaryDirectory();
    final dir = Directory('${temp.path}/sg_image_cache');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    _cacheDir = dir;
    return dir;
  }

  String _cacheKey(String resolvedUrl) {
    // Keep the full encoded URL to avoid cache key collisions between
    // products whose uploaded files share the same original filename.
    return base64Url.encode(utf8.encode(resolvedUrl)).replaceAll('=', '');
  }

  Future<File?> getCachedFile(String rawUrl) async {
    if (kIsWeb) return null;
    final url = AppConfig.resolveImageUrl(rawUrl);
    if (url.isEmpty) return null;
    final dir = await _getCacheDir();
    final file = File('${dir.path}/${_cacheKey(url)}.img');
    if (await file.exists() && await file.length() > 0) {
      return file;
    }
    return null;
  }

  Future<File?> fetchAndCache(String rawUrl) async {
    if (kIsWeb) return null;
    try {
      final url = AppConfig.resolveImageUrl(rawUrl);
      if (url.isEmpty) return null;

      final cached = await getCachedFile(url);
      if (cached != null) return cached;

      if (_inFlight.containsKey(url)) {
        return _inFlight[url];
      }

      final future = _downloadToCache(url);
      _inFlight[url] = future;
      try {
        return await future;
      } finally {
        _inFlight.remove(url);
      }
    } catch (e) {
      debugPrint('ImageSyncService fetch failed for $rawUrl: $e');
      return null;
    }
  }

  Future<File?> _downloadToCache(String url) async {
    try {
      final res = await http.get(Uri.parse(url)).timeout(const Duration(seconds: 20));
      if (res.statusCode == 200 && res.bodyBytes.isNotEmpty) {
        final dir = await _getCacheDir();
        final file = File('${dir.path}/${_cacheKey(url)}.img');
        await file.writeAsBytes(res.bodyBytes, flush: true);
        return file;
      }
    } catch (e) {
      debugPrint('ImageSyncService error for $url: $e');
    }
    return null;
  }

  /// Syncs a batch of up to 100+ image URLs using a bounded worker pool of 6 workers.
  Future<void> syncBatch(
    List<String> rawUrls, {
    void Function(int completed, int total)? onProgress,
  }) async {
    if (kIsWeb) return;
    final unique = rawUrls
        .map(AppConfig.resolveImageUrl)
        .where((u) => u.isNotEmpty)
        .toSet()
        .toList();
    if (unique.isEmpty) return;

    int completed = 0;
    int nextIndex = 0;
    final total = unique.length;

    Future<void> worker() async {
      while (true) {
        if (nextIndex >= total) break;
        final url = unique[nextIndex++];
        await fetchAndCache(url);
        completed++;
        onProgress?.call(completed, total);
      }
    }

    final workerCount = total < maxConcurrentDownloads ? total : maxConcurrentDownloads;
    await Future.wait(List.generate(workerCount, (_) => worker()));
  }
}
