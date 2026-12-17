import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/job_provider.dart';
import '../providers/learning_provider.dart';
import '../widgets/common_widgets.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _nameCtrl = TextEditingController();
  final _locationCtrl = TextEditingController();
  final _yearsCtrl = TextEditingController();
  String _expLevel = 'Fresher';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final user = context.read<AuthProvider>().user;
      if (user != null) {
        _nameCtrl.text = user.fullName;
        _locationCtrl.text = user.preferredLocation ?? '';
        _expLevel = user.experienceLevel ?? 'Fresher';
        if (user.yearsOfExperience != null) {
          _yearsCtrl.text = user.yearsOfExperience.toString();
        }
      }
      context.read<JobProvider>().loadSavedJobs();
      context.read<LearningProvider>().loadProgress();
    });
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _locationCtrl.dispose();
    _yearsCtrl.dispose();
    super.dispose();
  }

  Future<void> _saveProfile() async {
    final ok = await context.read<AuthProvider>().updateProfile(
          fullName: _nameCtrl.text.trim(),
          preferredLocation: _locationCtrl.text.trim(),
          experienceLevel: _expLevel,
          yearsOfExperience: double.tryParse(_yearsCtrl.text.trim()),
        );
    if (ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Profile updated successfully')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final jobProv = context.watch<JobProvider>();
    final learnProv = context.watch<LearningProvider>();
    final user = auth.user;

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Profile'),
        actions: [
          IconButton(
            tooltip: 'Logout',
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await auth.logout();
              if (context.mounted) {
                Navigator.of(context).pushNamedAndRemoveUntil('/login', (_) => false);
              }
            },
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (auth.error != null) ErrorBanner(message: auth.error!),
          SectionCard(
            title: user?.email ?? 'Account Details',
            icon: Icons.account_circle_outlined,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextField(
                  controller: _nameCtrl,
                  decoration: const InputDecoration(labelText: 'Full Name'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _locationCtrl,
                  decoration: const InputDecoration(labelText: 'Preferred Location'),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _expLevel,
                  decoration: const InputDecoration(labelText: 'Experience Level'),
                  items: const [
                    DropdownMenuItem(value: 'Fresher', child: Text('Fresher')),
                    DropdownMenuItem(value: '1-2 Years', child: Text('1-2 Years')),
                    DropdownMenuItem(value: '3-5 Years', child: Text('3-5 Years')),
                    DropdownMenuItem(value: 'Senior', child: Text('Senior')),
                  ],
                  onChanged: (v) => setState(() => _expLevel = v ?? 'Fresher'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _yearsCtrl,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(labelText: 'Years of Experience'),
                ),
                const SizedBox(height: 14),
                ElevatedButton(
                  onPressed: auth.isLoading ? null : _saveProfile,
                  child: const Text('Save Preferences'),
                ),
              ],
            ),
          ),
          SectionCard(
            title: 'Saved Jobs (${jobProv.savedJobs.length})',
            icon: Icons.bookmark_outline,
            child: jobProv.savedJobs.isEmpty
                ? const Text('No saved jobs yet.')
                : Column(
                    children: jobProv.savedJobs
                        .map(
                          (j) => ListTile(
                            contentPadding: EdgeInsets.zero,
                            title: Text(j.title, style: const TextStyle(fontWeight: FontWeight.w600)),
                            subtitle: Text('${j.company} • ${j.location}'),
                            trailing: IconButton(
                              icon: const Icon(Icons.delete_outline, color: AppColors.error),
                              onPressed: () => jobProv.toggleSaveJob(j.id),
                            ),
                          ),
                        )
                        .toList(),
                  ),
          ),
          SectionCard(
            title: 'Learning Progress (${learnProv.progressList.length})',
            icon: Icons.track_changes_outlined,
            child: learnProv.progressList.isEmpty
                ? const Text('No learning progress tracked yet.')
                : Column(
                    children: learnProv.progressList
                        .map(
                          (p) => Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Text(p.skillName, style: const TextStyle(fontWeight: FontWeight.w700)),
                                    Text('${p.status} (${p.progressPercent.toStringAsFixed(0)}%)',
                                        style: const TextStyle(fontSize: 12, color: AppColors.primary)),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                LinearProgressIndicator(
                                  value: (p.progressPercent / 100).clamp(0.0, 1.0),
                                  minHeight: 6,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                              ],
                            ),
                          ),
                        )
                        .toList(),
                  ),
          ),
        ],
      ),
    );
  }
}
