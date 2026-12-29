import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';

class AuthCallbackScreen extends StatefulWidget {
  final Uri? callbackUri;

  const AuthCallbackScreen({super.key, this.callbackUri});

  @override
  State<AuthCallbackScreen> createState() => _AuthCallbackScreenState();
}

class _AuthCallbackScreenState extends State<AuthCallbackScreen> {
  String? _errorMessage;
  bool _processing = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _processCallback());
  }

  Map<String, String> _extractParams(Uri uri) {
    final params = <String, String>{...uri.queryParameters};
    if (uri.fragment.contains('?')) {
      final fragQuery = uri.fragment.split('?').last;
      params.addAll(Uri.splitQueryString(fragQuery));
    }
    return params;
  }

  Future<void> _processCallback() async {
    final uri = widget.callbackUri ?? Uri.base;
    final params = _extractParams(uri);
    final errorParam = (params['error'] ?? '').trim();
    final code = (params['code'] ?? '').trim();
    final state = (params['state'] ?? '').trim();

    if (errorParam.isNotEmpty) {
      if (mounted) {
        setState(() {
          _errorMessage = errorParam;
          _processing = false;
        });
      }
      return;
    }

    if (code.isEmpty) {
      if (mounted) {
        setState(() {
          _errorMessage = 'Authentication failed: no authorization code was returned.';
          _processing = false;
        });
      }
      return;
    }

    try {
      await context.read<AuthProvider>().exchangeOAuthCode(code, state: state);
      if (!mounted) return;
      Navigator.of(context).pushNamedAndRemoveUntil('/', (route) => false);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = e.toString().isNotEmpty
            ? e.toString()
            : 'Sign-in could not be verified. The code may have expired. Please try again.';
        _processing = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(gradient: AppGradients.heroBanner),
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Container(
              constraints: const BoxConstraints(maxWidth: 420),
              padding: const EdgeInsets.all(28),
              decoration: BoxDecoration(
                color: AppColors.white,
                borderRadius: BorderRadius.circular(24),
                border: Border.all(color: AppColors.surfaceBorder),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.05),
                    blurRadius: 24,
                    offset: const Offset(0, 10),
                  ),
                ],
              ),
              child: _processing
                  ? const Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        CircularProgressIndicator(color: AppColors.orangeDeep),
                        SizedBox(height: 18),
                        Text(
                          'Completing sign-in...',
                          style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                        ),
                        SizedBox(height: 6),
                        Text(
                          'Exchanging authorization code and loading your profile.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: AppColors.textMuted, fontSize: 13.5),
                        ),
                      ],
                    )
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Container(
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: Colors.red.shade50,
                            shape: BoxShape.circle,
                          ),
                          child: Icon(Icons.error_outline_rounded, color: Colors.red.shade700, size: 36),
                        ),
                        const SizedBox(height: 16),
                        const Text(
                          'Authentication Failed',
                          style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          _errorMessage ?? 'Unable to complete sign-in.',
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: AppColors.textMuted, fontSize: 13.5),
                        ),
                        const SizedBox(height: 22),
                        GradientButton(
                          onPressed: () => Navigator.of(context).pushNamedAndRemoveUntil('/', (route) => false),
                          child: const Text('Back to Sign In'),
                        ),
                      ],
                    ),
            ),
          ),
        ),
      ),
    );
  }
}
