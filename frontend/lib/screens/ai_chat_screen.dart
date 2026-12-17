import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/app_theme.dart';
import '../providers/learning_provider.dart';
import '../widgets/common_widgets.dart';

class AiChatScreen extends StatefulWidget {
  const AiChatScreen({super.key});

  @override
  State<AiChatScreen> createState() => _AiChatScreenState();
}

class _AiChatScreenState extends State<AiChatScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabCtrl;
  final _queryCtrl = TextEditingController();
  final _skillCtrl = TextEditingController(text: 'Python');
  int _days = 30;
  String _level = 'beginner';

  @override
  void initState() {
    super.initState();
    _tabCtrl = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabCtrl.dispose();
    _queryCtrl.dispose();
    _skillCtrl.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final text = _queryCtrl.text.trim();
    if (text.isEmpty) return;
    _queryCtrl.clear();
    await context.read<LearningProvider>().sendChatMessage(text);
  }

  @override
  Widget build(BuildContext context) {
    final prov = context.watch<LearningProvider>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Learning Assistant (RAG)'),
        bottom: TabBar(
          controller: _tabCtrl,
          tabs: const [
            Tab(icon: Icon(Icons.chat_bubble_outline), text: 'Q&A Chat'),
            Tab(icon: Icon(Icons.map_outlined), text: 'Roadmap'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabCtrl,
        children: [
          _buildChatTab(prov),
          _buildRoadmapTab(prov),
        ],
      ),
    );
  }

  Widget _buildChatTab(LearningProvider prov) {
    final suggestions = [
      'How do I learn AWS Glue?',
      'What should I study before learning Apache Spark?',
      'Explain Docker with practical examples.',
    ];

    return Column(
      children: [
        if (prov.chatMessages.isEmpty)
          Padding(
            padding: const EdgeInsets.all(14),
            child: Wrap(
              spacing: 8,
              runSpacing: 8,
              children: suggestions
                  .map(
                    (s) => ActionChip(
                      label: Text(s, style: const TextStyle(fontSize: 12)),
                      onPressed: () {
                        _queryCtrl.text = s;
                        _send();
                      },
                    ),
                  )
                  .toList(),
            ),
          ),
        Expanded(
          child: prov.chatMessages.isEmpty
              ? const EmptyStateView(
                  icon: Icons.smart_toy_outlined,
                  title: 'Grounded RAG Assistant',
                  subtitle:
                      'Ask questions about technical skills and get answers grounded in curated docs with verified links.',
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: prov.chatMessages.length,
                  itemBuilder: (context, idx) {
                    final msg = prov.chatMessages[idx];
                    final isUser = msg.role == 'user';
                    return Align(
                      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                      child: Container(
                        margin: const EdgeInsets.only(bottom: 12),
                        padding: const EdgeInsets.all(14),
                        constraints: const BoxConstraints(maxWidth: 540),
                        decoration: BoxDecoration(
                          color: isUser ? AppColors.primary : Colors.white,
                          borderRadius: BorderRadius.circular(14),
                          border: isUser ? null : Border.all(color: AppColors.border),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              msg.content,
                              style: TextStyle(
                                color: isUser ? Colors.white : AppColors.textPrimary,
                                height: 1.4,
                              ),
                            ),
                            if (!isUser && msg.sources.isNotEmpty) ...[
                              const Divider(height: 18),
                              const Text(
                                'Verified Sources:',
                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                              ),
                              const SizedBox(height: 4),
                              ...msg.sources.map(
                                (src) => InkWell(
                                  onTap: () {
                                    if (src.url != null) {
                                      launchUrl(Uri.parse(src.url!));
                                    }
                                  },
                                  child: Padding(
                                    padding: const EdgeInsets.only(top: 4),
                                    child: Text(
                                      '• ${src.title} (${(src.score * 100).toStringAsFixed(0)}%)',
                                      style: const TextStyle(
                                        fontSize: 12,
                                        color: AppColors.primaryLight,
                                        decoration: TextDecoration.underline,
                                      ),
                                    ),
                                  ),
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    );
                  },
                ),
        ),
        if (prov.isChatting) const LinearProgressIndicator(),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _queryCtrl,
                  onSubmitted: (_) => _send(),
                  decoration: const InputDecoration(
                    hintText: 'Ask about AWS Glue, Spark, Docker, Python...',
                  ),
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filled(
                onPressed: prov.isChatting ? null : _send,
                icon: const Icon(Icons.send),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildRoadmapTab(LearningProvider prov) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (prov.error != null) ErrorBanner(message: prov.error!),
        SectionCard(
          title: 'Generate Study Roadmap',
          icon: Icons.route,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextField(
                controller: _skillCtrl,
                decoration: const InputDecoration(labelText: 'Target Skill (e.g., Python, Docker)'),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<int>(
                      initialValue: _days,
                      decoration: const InputDecoration(labelText: 'Duration'),
                      items: const [
                        DropdownMenuItem(value: 14, child: Text('14 Days')),
                        DropdownMenuItem(value: 30, child: Text('30 Days')),
                        DropdownMenuItem(value: 60, child: Text('60 Days')),
                      ],
                      onChanged: (v) => setState(() => _days = v ?? 30),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: _level,
                      decoration: const InputDecoration(labelText: 'Level'),
                      items: const [
                        DropdownMenuItem(value: 'beginner', child: Text('Beginner')),
                        DropdownMenuItem(value: 'intermediate', child: Text('Intermediate')),
                        DropdownMenuItem(value: 'advanced', child: Text('Advanced')),
                      ],
                      onChanged: (v) => setState(() => _level = v ?? 'beginner'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              ElevatedButton(
                onPressed: prov.isLoading
                    ? null
                    : () => prov.generateRoadmap(
                          skill: _skillCtrl.text.trim(),
                          days: _days,
                          level: _level,
                        ),
                child: prov.isLoading
                    ? const SizedBox(
                        height: 18,
                        width: 18,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                      )
                    : const Text('Generate Grounded Roadmap'),
              ),
            ],
          ),
        ),
        if (prov.roadmapText != null)
          SectionCard(
            title: 'Your Roadmap',
            icon: Icons.fact_check_outlined,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(prov.roadmapText!, style: const TextStyle(height: 1.45)),
                if (prov.roadmapSources.isNotEmpty) ...[
                  const Divider(height: 20),
                  const Text('References:', style: TextStyle(fontWeight: FontWeight.w700)),
                  ...prov.roadmapSources.map(
                    (s) => Text('• ${s.title}: ${s.url ?? ''}',
                        style: const TextStyle(fontSize: 12, color: AppColors.primaryLight)),
                  ),
                ],
              ],
            ),
          ),
      ],
    );
  }
}
