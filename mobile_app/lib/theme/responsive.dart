import 'package:flutter/material.dart';

/// Helpers that keep the same Flutter UI fluid on phones, tablets and desktop/web.
class Responsive {
  static double width(BuildContext context) => MediaQuery.sizeOf(context).width;

  static bool isMobile(BuildContext context) => width(context) < 600;
  static bool isTablet(BuildContext context) => width(context) >= 600 && width(context) < 1024;
  static bool isDesktop(BuildContext context) => width(context) >= 1024;

  static int gridCrossAxisCount(BuildContext context, {int mobile = 2, int tablet = 3, int desktop = 4}) {
    final w = width(context);
    if (w >= 1280) return desktop + 1;
    if (w >= 1024) return desktop;
    if (w >= 600) return tablet;
    return mobile;
  }

  /// Constrains wide layouts on desktop/web so cards never stretch awkwardly.
  static Widget centered(
    BuildContext context, {
    required Widget child,
    double maxWidth = 1080,
    EdgeInsetsGeometry padding = const EdgeInsets.symmetric(horizontal: 16),
  }) {
    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: maxWidth),
        child: Padding(padding: padding, child: child),
      ),
    );
  }

  static double horizontalPadding(BuildContext context) =>
      isDesktop(context) ? 28 : (isTablet(context) ? 20 : 14);
}
