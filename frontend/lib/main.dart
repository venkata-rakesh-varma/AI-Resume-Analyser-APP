import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'core/app_theme.dart';
import 'core/token_storage.dart';
import 'providers/auth_provider.dart';
import 'providers/dashboard_provider.dart';
import 'providers/job_provider.dart';
import 'providers/learning_provider.dart';
import 'providers/resume_provider.dart';
import 'screens/ai_chat_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/job_recommendations_screen.dart';
import 'screens/learning_recommendations_screen.dart';
import 'screens/login_screen.dart';
import 'screens/profile_screen.dart';
import 'screens/register_screen.dart';
import 'screens/resume_analysis_screen.dart';
import 'screens/resume_history_screen.dart';
import 'screens/resume_improvement_screen.dart';
import 'screens/resume_upload_screen.dart';
import 'screens/skill_gap_screen.dart';
import 'screens/splash_screen.dart';
import 'services/api_client.dart';
import 'services/auth_service.dart';
import 'services/dashboard_service.dart';
import 'services/job_service.dart';
import 'services/learning_service.dart';
import 'services/resume_service.dart';

void main() {
  final tokenStore = SecureTokenStore();
  final apiClient = ApiClient(tokenStore: tokenStore);
  runApp(
    AiResumeAnalyzerApp(
      apiClient: apiClient,
      tokenStore: tokenStore,
    ),
  );
}

class AiResumeAnalyzerApp extends StatelessWidget {
  const AiResumeAnalyzerApp({
    super.key,
    required this.apiClient,
    required this.tokenStore,
  });

  final ApiClient apiClient;
  final TokenStore tokenStore;

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => AuthProvider(
            authService: AuthService(apiClient),
            tokenStore: tokenStore,
          ),
        ),
        ChangeNotifierProvider(
          create: (_) => ResumeProvider(ResumeService(apiClient)),
        ),
        ChangeNotifierProvider(
          create: (_) => JobProvider(JobService(apiClient)),
        ),
        ChangeNotifierProvider(
          create: (_) => LearningProvider(LearningService(apiClient)),
        ),
        ChangeNotifierProvider(
          create: (_) => DashboardProvider(DashboardService(apiClient)),
        ),
      ],
      child: MaterialApp(
        title: 'AI Resume Analyzer',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        initialRoute: '/',
        routes: {
          '/': (_) => const SplashScreen(),
          '/login': (_) => const LoginScreen(),
          '/register': (_) => const RegisterScreen(),
          '/dashboard': (_) => const DashboardScreen(),
          '/resume-upload': (_) => const ResumeUploadScreen(),
          '/resume-analysis': (_) => const ResumeAnalysisScreen(),
          '/jobs': (_) => const JobRecommendationsScreen(),
          '/skill-gap': (_) => const SkillGapScreen(),
          '/learning': (_) => const LearningRecommendationsScreen(),
          '/ai-chat': (_) => const AiChatScreen(),
          '/resume-improve': (_) => const ResumeImprovementScreen(),
          '/profile': (_) => const ProfileScreen(),
          '/resume-history': (_) => const ResumeHistoryScreen(),
        },
      ),
    );
  }
}
