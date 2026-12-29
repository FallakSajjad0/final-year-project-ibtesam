import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';
import '../config/app_config.dart';
import '../models/models.dart';
import '../services/api_service.dart';

class AuthProvider extends ChangeNotifier {
  final ApiService api;
  UserModel? user;
  String? token;
  bool isLoading = false;
  bool initialized = false;

  AuthProvider(this.api);

  bool get isAuthenticated => token != null && user != null;

  Future<void> tryRestoreSession() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final savedToken = prefs.getString('auth_token');
      if (savedToken != null && savedToken.isNotEmpty) {
        api.setToken(savedToken);
        try {
          final data = await api
              .get('/api/auth/me')
              .timeout(const Duration(seconds: 5));
          token = savedToken;
          user = UserModel.fromJson(data['user']);
        } catch (_) {
          await prefs.remove('auth_token');
          api.setToken(null);
          token = null;
          user = null;
        }
      }
    } catch (e) {
      debugPrint('Session restore failed: $e');
      api.setToken(null);
      token = null;
      user = null;
    } finally {
      // Always release the startup spinner, even when storage/network fails.
      initialized = true;
      notifyListeners();
    }
  }

  Future<void> login(String email, String password) async {
    isLoading = true;
    notifyListeners();
    try {
      final data = await api.post('/api/auth/login', {
        'email': email.trim(),
        'password': password,
      });
      token = data['token'];
      user = UserModel.fromJson(data['user']);
      api.setToken(token);
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('auth_token', token!);
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  Future<void> register({
    required String name,
    required String email,
    required String password,
    String phone = '',
    String address = '',
  }) async {
    isLoading = true;
    notifyListeners();
    try {
      final data = await api.post('/api/auth/register', {
        'name': name.trim(),
        'email': email.trim(),
        'password': password,
        'phone': phone.trim(),
        'address': address.trim(),
      });
      token = data['token'];
      user = UserModel.fromJson(data['user']);
      api.setToken(token);
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('auth_token', token!);
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  Future<void> updateProfile({
    required String name,
    required String phone,
    required String address,
  }) async {
    final data = await api.put('/api/auth/me', {
      'name': name,
      'phone': phone,
      'address': address,
    });
    user = UserModel.fromJson(data['user']);
    notifyListeners();
  }

  Future<void> launchOAuthLogin(String provider) async {
    final providers = await api.get('/api/auth/oauth/providers');
    final info = providers[provider] as Map<String, dynamic>? ?? {};
    if (info['enabled'] != true) {
      throw ApiException(
        '${provider[0].toUpperCase()}${provider.substring(1)} OAuth is not configured on the server yet. Add its Client ID & Secret in backend .env.',
        503,
      );
    }
    final uri = kIsWeb
        ? Uri.parse('${AppConfig.apiBaseUrl}/api/auth/oauth/$provider/login').replace(
            queryParameters: {'next': 'web', 'web_origin': Uri.base.origin},
          )
        : Uri.parse('${AppConfig.apiBaseUrl}/api/auth/oauth/$provider/login?next=mobile');
    final launched = await launchUrl(
      uri,
      mode: kIsWeb ? LaunchMode.platformDefault : LaunchMode.externalApplication,
      webOnlyWindowName: kIsWeb ? '_self' : null,
    );
    if (!launched) {
      throw ApiException('Could not open browser for $provider sign-in.', 500);
    }
  }

  Future<void> exchangeOAuthCode(String code, {String state = ''}) async {
    final trimmedCode = code.trim();
    if (trimmedCode.isEmpty) {
      throw ApiException('Missing authorization code.', 400);
    }
    final data = await api.post('/api/auth/oauth/exchange', {
      'code': trimmedCode,
      'state': state.trim(),
    });
    final jwtToken = (data['token'] ?? '').toString().trim();
    if (jwtToken.isEmpty) {
      throw ApiException('Authentication server did not return a session token.', 401);
    }
    await completeOAuthWithToken(jwtToken);
  }

  Future<void> completeOAuthWithToken(String jwtToken) async {
    final trimmed = jwtToken.trim();
    if (trimmed.isEmpty) {
      throw ApiException('Missing authentication token.', 401);
    }
    api.setToken(trimmed);
    try {
      final data = await api.get('/api/auth/me');
      token = trimmed;
      user = UserModel.fromJson(data['user']);
      initialized = true;
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('auth_token', trimmed);
      notifyListeners();
    } catch (e) {
      api.setToken(null);
      token = null;
      user = null;
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove('auth_token');
      notifyListeners();
      rethrow;
    }
  }

  Future<void> logout() async {
    token = null;
    user = null;
    api.setToken(null);
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('auth_token');
    notifyListeners();
  }
}
