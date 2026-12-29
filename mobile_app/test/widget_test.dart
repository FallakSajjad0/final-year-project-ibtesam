import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:smart_garments_app/main.dart';
import 'package:smart_garments_app/providers/auth_provider.dart';
import 'package:smart_garments_app/providers/shop_provider.dart';
import 'package:smart_garments_app/screens/auth_callback_screen.dart';
import 'package:smart_garments_app/services/api_service.dart';

class _FakeApiService extends ApiService {
  final bool shouldFailExchange;
  _FakeApiService({this.shouldFailExchange = false});

  @override
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> data) async {
    if (path == '/api/auth/oauth/exchange') {
      if (shouldFailExchange) {
        throw ApiException('Authorization code has expired.', 401);
      }
      return {
        'token': 'exchanged.jwt.token',
        'user': {
          'id': 1,
          'name': 'Web Customer',
          'email': 'webcustomer@example.com',
          'phone': '',
          'address': '',
          'role': 'customer',
        },
      };
    }
    return {};
  }

  @override
  Future<Map<String, dynamic>> get(String path, {Map<String, String>? query}) async {
    if (path == '/api/auth/me') {
      return {
        'user': {
          'id': 1,
          'name': 'Web Customer',
          'email': 'webcustomer@example.com',
          'phone': '',
          'address': '',
          'role': 'customer',
        },
      };
    }
    if (path == '/api/categories') return {'categories': []};
    if (path == '/api/products') {
      return {
        'products': [],
        'filters': {'occasions': [], 'colors': []},
      };
    }
    return {};
  }
}

void main() {
  testWidgets('SmartGarmentsApp renders without errors', (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});
    final api = ApiService();
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider(create: (_) => AuthProvider(api)),
          ChangeNotifierProvider(create: (_) => ShopProvider(api)),
        ],
        child: const SmartGarmentsApp(),
      ),
    );
    expect(find.byType(MaterialApp), findsOneWidget);
  });

  testWidgets('AuthCallbackScreen exchanges one-time code, loads profile, and redirects to dashboard',
      (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});
    final api = _FakeApiService();
    final auth = AuthProvider(api);

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider.value(value: auth),
          ChangeNotifierProvider(create: (_) => ShopProvider(api)),
        ],
        child: MaterialApp(
          initialRoute: '/auth/callback',
          routes: {
            '/': (_) => const Scaffold(body: Text('Dashboard Home')),
            '/auth/callback': (_) => AuthCallbackScreen(
                  callbackUri: Uri.parse('http://localhost:7357/auth/callback?code=one-time-code&state=valid-state'),
                ),
          },
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(auth.isAuthenticated, isTrue);
    expect(auth.user?.email, 'webcustomer@example.com');
    expect(find.text('Dashboard Home'), findsOneWidget);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getString('auth_token'), 'exchanged.jwt.token');
  });

  testWidgets('AuthCallbackScreen handles expired/invalid code cleanly',
      (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});
    final api = _FakeApiService(shouldFailExchange: true);
    final auth = AuthProvider(api);

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider.value(value: auth),
          ChangeNotifierProvider(create: (_) => ShopProvider(api)),
        ],
        child: MaterialApp(
          home: AuthCallbackScreen(
            callbackUri: Uri.parse('http://localhost:7357/auth/callback?code=expired-code&state=valid-state'),
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(auth.isAuthenticated, isFalse);
    expect(find.text('Authentication Failed'), findsOneWidget);
    expect(find.text('Back to Sign In'), findsOneWidget);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getString('auth_token'), isNull);
  });
}
