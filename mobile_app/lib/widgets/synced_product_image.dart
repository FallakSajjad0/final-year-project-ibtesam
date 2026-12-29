import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import '../config/app_config.dart';
import '../theme/app_theme.dart';

/// Displays product images from the Flask backend on both Android and Web.
/// Loads the resolved URL directly so a failed disk-cache/path_provider step
/// can never leave a product card stuck on a spinner or blank.
class SyncedProductImage extends StatelessWidget {
  final String imageUrl;
  final BoxFit fit;
  final double fallbackIconSize;

  const SyncedProductImage({
    super.key,
    required this.imageUrl,
    this.fit = BoxFit.cover,
    this.fallbackIconSize = 42,
  });

  Widget _fallback(BuildContext context) => Container(
        decoration: const BoxDecoration(gradient: AppGradients.skyBreeze),
        child: Icon(
          Icons.checkroom_rounded,
          size: fallbackIconSize,
          color: AppColors.skyDeep,
        ),
      );

  @override
  Widget build(BuildContext context) {
    final resolved = AppConfig.resolveImageUrl(imageUrl.trim());
    if (resolved.isEmpty) {
      return _fallback(context);
    }

    return Image.network(
      resolved,
      fit: fit,
      cacheWidth: kIsWeb ? null : 840,
      loadingBuilder: (context, child, loadingProgress) {
        if (loadingProgress == null) return child;
        return Stack(
          fit: StackFit.expand,
          children: [
            _fallback(context),
            Center(
              child: SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: AppColors.orangeDeep,
                  value: loadingProgress.expectedTotalBytes != null
                      ? loadingProgress.cumulativeBytesLoaded /
                          loadingProgress.expectedTotalBytes!
                      : null,
                ),
              ),
            ),
          ],
        );
      },
      errorBuilder: (context, error, stackTrace) {
        debugPrint('SyncedProductImage failed: $resolved -> $error');
        return _fallback(context);
      },
    );
  }
}
