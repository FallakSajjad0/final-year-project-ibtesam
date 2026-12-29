import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'config/app_config.dart';
import 'providers/auth_provider.dart';
import 'providers/shop_provider.dart';
import 'screens/auth_callback_screen.dart';
import 'screens/auth_screen.dart';
import 'screens/home_screen.dart';
import 'services/api_service.dart';
import 'theme/app_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();

  final apiService = ApiService();
  final isWebCallback = kIsWeb &&
      (Uri.base.path == '/auth/callback' || Uri.base.fragment.startsWith('/auth/callback'));

  debugPrint('API BASE URL: ${AppConfig.apiBaseUrl}');

  final authProvider = AuthProvider(apiService);
  if (!isWebCallback) {
    authProvider.tryRestoreSession();
  }

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: authProvider),
        ChangeNotifierProvider(create: (_) => ShopProvider(apiService)),
      ],
      child: SmartGarmentsApp(
        initialRoute: isWebCallback ? '/auth/callback' : '/',
      ),
    ),
  );
}

class SmartGarmentsApp extends StatelessWidget {
  final String initialRoute;

  const SmartGarmentsApp({super.key, this.initialRoute = '/'});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RG Garments',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      initialRoute: initialRoute,
      onGenerateRoute: (settings) {
        final name = settings.name ?? '/';
        if (name.startsWith('/auth/callback')) {
          return MaterialPageRoute(
            settings: settings,
            builder: (_) => const AuthCallbackScreen(),
          );
        }
        return MaterialPageRoute(
          settings: settings,
          builder: (_) => Consumer<AuthProvider>(
            builder: (ctx, auth, _) {
              if (!auth.initialized) {
                return const Scaffold(
                  body: Center(
                    child: CircularProgressIndicator(color: AppColors.orangeDeep),
                  ),
                );
              }
              return AnimatedSwitcher(
                duration: const Duration(milliseconds: 280),
                child: auth.isAuthenticated
                    ? const HomeScreen(key: ValueKey('home'))
                    : const AuthScreen(key: ValueKey('auth')),
              );
            },
          ),
        );
      },
    );
  }
}
