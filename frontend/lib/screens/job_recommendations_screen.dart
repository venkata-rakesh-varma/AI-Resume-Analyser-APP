import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/job_provider.dart';
import '../providers/resume_provider.dart';
import '../widgets/charts_widgets.dart';
import '../widgets/common_widgets.dart';
import 'job_details_screen.dart';

class JobRecommendationsScreen extends StatefulWidget {
  const JobRecommendationsScreen({super.key});

  @override
  State<JobRecommendationsScreen> createState() => _JobRecommendationsScreenState();
}

class _JobRecommendationsScreenState extends State<JobRecommendationsScreen> {
  final _locationCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final jobProv = context.read<JobProvider>();
      final user = context.read<AuthProvider>().user;
      if (user?.preferredLocation != null) {
        _locationCtrl.text = user!.preferredLocation!;
      }
      jobProv.loadSavedJobs();
      if (jobProv.recommendations.isEmpty && jobProv.allJobs.isEmpty) {
        final profile = context.read<ResumeProvider>().currentProfile;
        if (profile != null) {
          jobProv.loadRecommendations(
            profile: profile,
            resumeText: context.read<ResumeProvider>().currentResumeText,
            preferredLocation: user?.preferredLocation,
            preferredExperienceLevel: user?.experienceLevel,
            yearsOfExperience: user?.yearsOfExperience,
          );
        } else {
          jobProv.loadJobs();
        }
      }
    });
  }

  @override
  void dispose() {
    _locationCtrl.dispose();
    super.dispose();
  }

  void _refreshMatches() {
    final profile = context.read<ResumeProvider>().currentProfile;
    if (profile == null) {
      context.read<JobProvider>().loadJobs();
      return;
    }
    final user = context.read<AuthProvider>().user;
    context.read<JobProvider>().loadRecommendations(
          profile: profile,
          resumeText: context.read<ResumeProvider>().currentResumeText,
          preferredLocation: _locationCtrl.text.trim(),
          preferredExperienceLevel: user?.experienceLevel,
          yearsOfExperience: user?.yearsOfExperience,
        );
  }

  @override
  Widget build(BuildContext context) {
    final jobProv = context.watch<JobProvider>();
    final profile = context.watch<ResumeProvider>().currentProfile;

    return Scaffold(
      appBar: AppBar(title: const Text('Job Recommendations')),
      body: RefreshIndicator(
        onRefresh: () async => _refreshMatches(),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (jobProv.error != null) ErrorBanner(message: jobProv.error!),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _locationCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Preferred Location Filter (e.g., Remote)',
                      prefixIcon: Icon(Icons.location_on_outlined),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                ElevatedButton(
                  onPressed: jobProv.isLoading ? null : _refreshMatches,
                  child: const Text('Match'),
                ),
              ],
            ),
            const SizedBox(height: 14),
            if (jobProv.isLoading)
              const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (profile != null && jobProv.recommendations.isNotEmpty) ...[
              SectionCard(
                title: 'Top Job Match Scores',
                icon: Icons.bar_chart,
                child: JobMatchBarChart(
                  items: jobProv.recommendations
                      .map((r) => (label: r.title, value: r.matchPercentage))
                      .toList(),
                ),
              ),
              ...jobProv.recommendations.map((rec) {
                final saved = jobProv.isJobSaved(rec.jobId);
                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(14),
                    title: Row(
                      children: [
                        Expanded(
                          child: Text(
                            rec.title,
                            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                          decoration: BoxDecoration(
                            color: (rec.matchPercentage >= 70
                                    ? AppColors.success
                                    : AppColors.primaryLight)
                                .withValues(alpha: 0.14),
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: Text(
                            '${rec.matchPercentage.toStringAsFixed(1)}%',
                            style: TextStyle(
                              fontWeight: FontWeight.w800,
                              color: rec.matchPercentage >= 70
                                  ? AppColors.success
                                  : AppColors.primary,
                            ),
                          ),
                        ),
                      ],
                    ),
                    subtitle: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 4),
                        Text('${rec.company} • ${rec.location} • ${rec.experienceLevel}'),
                        const SizedBox(height: 8),
                        Text(
                          'Matched: ${rec.matchedSkills.length} | Missing: ${rec.missingSkills.length}',
                          style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                        ),
                      ],
                    ),
                    trailing: IconButton(
                      icon: Icon(
                        saved ? Icons.bookmark : Icons.bookmark_border,
                        color: saved ? AppColors.primary : AppColors.textSecondary,
                      ),
                      onPressed: () => jobProv.toggleSaveJob(rec.jobId),
                    ),
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => JobDetailsScreen(recommendation: rec),
                        ),
                      );
                    },
                  ),
                );
              }),
            ] else if (jobProv.allJobs.isNotEmpty) ...[
              const Padding(
                padding: EdgeInsets.only(bottom: 10),
                child: Text(
                  'Upload or analyze a resume to see personalized match scores. Showing all available roles:',
                  style: TextStyle(color: AppColors.textSecondary),
                ),
              ),
              ...jobProv.allJobs.map((job) => Card(
                    margin: const EdgeInsets.only(bottom: 10),
                    child: ListTile(
                      title: Text(job.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                      subtitle: Text('${job.company} • ${job.location} • ${job.experienceLevel}'),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () {
                        Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => JobDetailsScreen(job: job)),
                        );
                      },
                    ),
                  )),
            ] else
              EmptyStateView(
                icon: Icons.work_off_outlined,
                title: 'No Jobs Loaded',
                subtitle: 'Analyze your resume or tap Match to load available roles.',
                actionLabel: 'Upload Resume',
                onAction: () => Navigator.of(context).pushNamed('/resume-upload'),
              ),
          ],
        ),
      ),
    );
  }
}
