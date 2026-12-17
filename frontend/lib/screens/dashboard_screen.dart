import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/dashboard_provider.dart';
import '../providers/resume_provider.dart';
import '../widgets/charts_widgets.dart';
import '../widgets/common_widgets.dart';
import 'ai_chat_screen.dart';
import 'job_recommendations_screen.dart';
import 'learning_recommendations_screen.dart';
import 'profile_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _navIndex = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<DashboardProvider>().loadAnalytics();
    });
  }

  @override
  Widget build(BuildContext context) {
    final isWide = MediaQuery.of(context).size.width >= 820;

    final pages = [
      const _DashboardHomeTab(),
      const JobRecommendationsScreen(),
      const LearningRecommendationsScreen(),
      const AiChatScreen(),
      const ProfileScreen(),
    ];

    const destinations = [
      NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Dashboard'),
      NavigationDestination(icon: Icon(Icons.work_outline), label: 'Jobs'),
      NavigationDestination(icon: Icon(Icons.school_outlined), label: 'Learn'),
      NavigationDestination(icon: Icon(Icons.smart_toy_outlined), label: 'AI Chat'),
      NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
    ];

    if (isWide) {
      return Scaffold(
        body: Row(
          children: [
            NavigationRail(
              selectedIndex: _navIndex,
              onDestinationSelected: (i) => setState(() => _navIndex = i),
              labelType: NavigationRailLabelType.all,
              destinations: destinations
                  .map((d) => NavigationRailDestination(icon: d.icon, label: Text(d.label)))
                  .toList(),
            ),
            const VerticalDivider(width: 1),
            Expanded(child: pages[_navIndex]),
          ],
        ),
      );
    }

    return Scaffold(
      body: pages[_navIndex],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _navIndex,
        onDestinationSelected: (i) => setState(() => _navIndex = i),
        destinations: destinations,
      ),
    );
  }
}

class _DashboardHomeTab extends StatelessWidget {
  const _DashboardHomeTab();

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final dash = context.watch<DashboardProvider>();
    final analytics = dash.analytics;

    return Scaffold(
      appBar: AppBar(
        title: Text('Hi, ${auth.user?.fullName ?? 'Candidate'}'),
        actions: [
          IconButton(
            tooltip: 'Refresh Dashboard',
            icon: const Icon(Icons.refresh),
            onPressed: () => dash.loadAnalytics(),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => dash.loadAnalytics(),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (dash.error != null) ErrorBanner(message: dash.error!, onRetry: dash.loadAnalytics),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                ElevatedButton.icon(
                  icon: const Icon(Icons.upload_file),
                  label: const Text('Upload Resume'),
                  onPressed: () => Navigator.of(context).pushNamed('/resume-upload'),
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.analytics_outlined),
                  label: const Text('Skill Gaps'),
                  onPressed: () => Navigator.of(context).pushNamed('/skill-gap'),
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.auto_fix_high),
                  label: const Text('ATS & Improve'),
                  onPressed: () => Navigator.of(context).pushNamed('/resume-improve'),
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.history),
                  label: const Text('History'),
                  onPressed: () => Navigator.of(context).pushNamed('/resume-history'),
                ),
              ],
            ),
            const SizedBox(height: 16),
            if (dash.isLoading && analytics == null)
              const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (analytics != null) ...[
              GridView.count(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                crossAxisCount: MediaQuery.of(context).size.width >= 700 ? 4 : 2,
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
                childAspectRatio: 1.25,
                children: [
                  StatTile(
                    label: 'Resumes Analyzed',
                    value: '${analytics.totalResumesAnalyzed}',
                    icon: Icons.description_outlined,
                    color: AppColors.primary,
                  ),
                  StatTile(
                    label: 'Avg Job Match',
                    value: '${analytics.averageJobMatchPercentage.toStringAsFixed(1)}%',
                    icon: Icons.work_outline,
                    color: AppColors.success,
                  ),
                  StatTile(
                    label: 'Latest ATS Score',
                    value: '${analytics.latestAtsScore.toStringAsFixed(1)}%',
                    icon: Icons.speed,
                    color: AppColors.secondary,
                  ),
                  StatTile(
                    label: 'Learning Progress',
                    value: '${analytics.averageLearningProgress.toStringAsFixed(0)}%',
                    icon: Icons.school_outlined,
                    color: AppColors.warning,
                  ),
                ],
              ),
              const SizedBox(height: 14),
              SectionCard(
                title: 'Best Matching Jobs',
                icon: Icons.bar_chart,
                child: JobMatchBarChart(
                  items: analytics.bestMatchingJobs
                      .map((j) => (
                            label: (j['title'] ?? '').toString(),
                            value: ((j['match_percentage'] ?? 0) as num).toDouble(),
                          ))
                      .toList(),
                ),
              ),
              SectionCard(
                title: 'Most Common Missing Skills',
                icon: Icons.warning_amber_rounded,
                child: analytics.mostCommonMissingSkills.isEmpty
                    ? const Text('Upload and analyze a resume to see top missing skills.')
                    : Column(
                        children: analytics.mostCommonMissingSkills
                            .map(
                              (s) => Padding(
                                padding: const EdgeInsets.only(bottom: 8),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Text(
                                      (s['skill'] ?? '').toString().toUpperCase(),
                                      style: const TextStyle(fontWeight: FontWeight.w600),
                                    ),
                                    Chip(
                                      label: Text('${s['frequency']} jobs'),
                                      backgroundColor: AppColors.warning.withValues(alpha: 0.12),
                                    ),
                                  ],
                                ),
                              ),
                            )
                            .toList(),
                      ),
              ),
              SectionCard(
                title: 'Recent Analysis History',
                icon: Icons.history,
                child: analytics.recentAnalysisHistory.isEmpty
                    ? const Text('No analyzed resumes yet.')
                    : Column(
                        children: analytics.recentAnalysisHistory
                            .map(
                              (h) => ListTile(
                                contentPadding: EdgeInsets.zero,
                                title: Text((h['filename'] ?? 'Resume').toString()),
                                subtitle: Text(
                                  'Skills: ${h['skills_count'] ?? 0} • ATS: ${h['ats_score'] ?? '-'}%',
                                ),
                                trailing: const Icon(Icons.chevron_right),
                                onTap: () async {
                                  final id = (h['id'] as num?)?.toInt();
                                  if (id == null) return;
                                  final ok = await context.read<ResumeProvider>().selectHistoryItem(id);
                                  if (ok && context.mounted) {
                                    Navigator.of(context).pushNamed('/resume-analysis');
                                  }
                                },
                              ),
                            )
                            .toList(),
                      ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
