import 'package:flutter/material.dart';

/// Plain orange & white design system shared across mobile and web.
class AppColors {
  static const white = Color(0xFFFFFFFF);
  static const background = Color(0xFFFFFFFF);
  static const surfaceBorder = Color(0xFFFFE1CC);
  static const textPrimary = Color(0xFF2E180A);
  static const textMuted = Color(0xFF9A6B4A);

  // Core orange shades (the only accent colour in the app)
  static const orange = Color(0xFFF97316);
  static const orangeLight = Color(0xFFFF7A2F);
  static const orangeDeep = Color(0xFFEA580C);
  static const orangeSoft = Color(0xFFFFF2E8);
  static const orangeBorder = Color(0xFFFFD4B3);

  // Backwards-compatible accents kept so every screen stays strictly orange & white
  static const yellowWarm = orangeLight;
  static const skyBlue = orangeLight;
  static const skyDeep = orangeDeep;
  static const skySoft = orangeSoft;
}

class AppGradients {
  static const warmSunrise = LinearGradient(
    colors: [AppColors.orange, AppColors.orangeDeep],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const skyBreeze = LinearGradient(
    colors: [AppColors.orangeSoft, AppColors.white],
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
  );

  static const heroBanner = LinearGradient(
    colors: [AppColors.white, AppColors.orangeSoft],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const subtleGlow = LinearGradient(
    colors: [AppColors.white, AppColors.orangeSoft, AppColors.white],
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
  );
}

class AppTheme {
  static ThemeData get lightTheme {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: AppColors.orange,
      primary: AppColors.orangeDeep,
      onPrimary: AppColors.white,
      secondary: AppColors.orange,
      onSecondary: AppColors.white,
      surface: AppColors.white,
      onSurface: AppColors.textPrimary,
      error: const Color(0xFFDC2626),
      brightness: Brightness.light,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: AppColors.background,
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.iOS: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.linux: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.macOS: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.windows: FadeUpwardsPageTransitionsBuilder(),
        },
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: AppColors.white,
        foregroundColor: AppColors.textPrimary,
        elevation: 0,
        scrolledUnderElevation: 0.4,
        shadowColor: Color(0x1AEA580C),
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: AppColors.textPrimary,
          fontSize: 20,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.3,
        ),
      ),
      cardTheme: CardThemeData(
        color: AppColors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: AppColors.surfaceBorder, width: 1),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        hintStyle: const TextStyle(color: AppColors.textMuted),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AppColors.surfaceBorder),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AppColors.surfaceBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AppColors.orange, width: 1.8),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.orangeDeep,
          foregroundColor: AppColors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: AppColors.white,
        selectedColor: AppColors.orangeSoft,
        side: const BorderSide(color: AppColors.surfaceBorder),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        labelStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: AppColors.white,
        indicatorColor: AppColors.orangeSoft,
        surfaceTintColor: AppColors.white,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected ? AppColors.orangeDeep : AppColors.textMuted,
          );
        }),
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: AppColors.orangeDeep,
        contentTextStyle: const TextStyle(color: AppColors.white, fontWeight: FontWeight.w600),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ),
      splashFactory: InkSparkle.splashFactory,
    );
  }
}

/// Primary call-to-action button with smooth hover/press motion.
class GradientButton extends StatefulWidget {
  final VoidCallback? onPressed;
  final Widget child;
  final double height;

  const GradientButton({
    super.key,
    required this.onPressed,
    required this.child,
    this.height = 52,
  });

  @override
  State<GradientButton> createState() => _GradientButtonState();
}

class _GradientButtonState extends State<GradientButton> {
  bool _hovering = false;
  bool _pressing = false;

  @override
  Widget build(BuildContext context) {
    final disabled = widget.onPressed == null;
    final scale = disabled ? 1.0 : (_pressing ? 0.975 : (_hovering ? 1.015 : 1.0));
    return MouseRegion(
      cursor: disabled ? SystemMouseCursors.basic : SystemMouseCursors.click,
      onEnter: (_) => setState(() => _hovering = true),
      onExit: (_) => setState(() => _hovering = false),
      child: AnimatedScale(
        scale: scale,
        duration: const Duration(milliseconds: 180),
        curve: Curves.easeOutCubic,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOutCubic,
          decoration: BoxDecoration(
            gradient: disabled ? null : AppGradients.warmSunrise,
            color: disabled ? AppColors.surfaceBorder : null,
            borderRadius: BorderRadius.circular(14),
            boxShadow: disabled
                ? null
                : [
                    BoxShadow(
                      color: AppColors.orange.withValues(alpha: _hovering ? 0.42 : 0.26),
                      blurRadius: _hovering ? 22 : 14,
                      offset: Offset(0, _hovering ? 9 : 5),
                    ),
                  ],
          ),
          child: Material(
            color: Colors.transparent,
            borderRadius: BorderRadius.circular(14),
            child: InkWell(
              onTap: widget.onPressed,
              onTapDown: disabled ? null : (_) => setState(() => _pressing = true),
              onTapUp: disabled ? null : (_) => setState(() => _pressing = false),
              onTapCancel: disabled ? null : () => setState(() => _pressing = false),
              borderRadius: BorderRadius.circular(14),
              child: SizedBox(
                height: widget.height,
                child: Center(
                  child: DefaultTextStyle(
                    style: const TextStyle(
                      color: AppColors.white,
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                    ),
                    child: IconTheme(
                      data: const IconThemeData(color: AppColors.white),
                      child: widget.child,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
