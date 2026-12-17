import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:ai_resume_analyzer/core/token_storage.dart';
import 'package:ai_resume_analyzer/main.dart';
import 'package:ai_resume_analyzer/providers/auth_provider.dart';
import 'package:ai_resume_analyzer/screens/login_screen.dart';
import 'package:ai_resume_analyzer/screens/register_screen.dart';
import 'package:ai_resume_analyzer/services/api_client.dart';
import 'package:ai_resume_analyzer/services/auth_service.dart';

void main() {
  testWidgets('LoginScreen validates empty email and password', (tester) async {
    final tokenStore = InMemoryTokenStore();
    final apiClient = ApiClient(tokenStore: tokenStore);
    final authProv = AuthProvider(
      authService: AuthService(apiClient),
      tokenStore: tokenStore,
    );

    await tester.pumpWidget(
      ChangeNotifierProvider.value(
        value: authProv,
        child: const MaterialApp(home: LoginScreen()),
      ),
    );

    await tester.tap(find.text('Sign In'));
    await tester.pumpAndSettle();

    expect(find.text('Enter a valid email address'), findsOneWidget);
    expect(find.text('Enter your password (min 6 characters)'), findsOneWidget);
  });

  testWidgets('RegisterScreen validates required fields', (tester) async {
    final tokenStore = InMemoryTokenStore();
    final apiClient = ApiClient(tokenStore: tokenStore);
    final authProv = AuthProvider(
      authService: AuthService(apiClient),
      tokenStore: tokenStore,
    );

    await tester.pumpWidget(
      ChangeNotifierProvider.value(
        value: authProv,
        child: const MaterialApp(home: RegisterScreen()),
      ),
    );

    final submitBtn = find.widgetWithText(ElevatedButton, 'Create Account');
    await tester.ensureVisible(submitBtn);
    await tester.tap(submitBtn);
    await tester.pumpAndSettle();

    expect(find.text('Enter your full name'), findsOneWidget);
    expect(find.text('Enter a valid email'), findsOneWidget);
    expect(find.text('Password must be at least 8 characters'), findsOneWidget);
  });

  testWidgets('App boots splash screen cleanly', (tester) async {
    final tokenStore = InMemoryTokenStore();
    final apiClient = ApiClient(tokenStore: tokenStore);

    await tester.pumpWidget(
      AiResumeAnalyzerApp(apiClient: apiClient, tokenStore: tokenStore),
    );

    expect(find.text('AI Resume Analyzer'), findsOneWidget);
    await tester.pumpAndSettle();
    expect(find.text('Welcome Back'), findsOneWidget);
  });
}
