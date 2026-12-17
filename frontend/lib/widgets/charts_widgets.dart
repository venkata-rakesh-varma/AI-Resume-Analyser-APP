import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import '../core/app_theme.dart';

class JobMatchBarChart extends StatelessWidget {
  const JobMatchBarChart({super.key, required this.items});

  /// Each entry must have `label` (String) and `value` (double 0..100).
  final List<({String label, double value})> items;

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) {
      return const SizedBox(
        height: 140,
        child: Center(child: Text('No job match data yet')),
      );
    }

    final display = items.take(5).toList();

    return SizedBox(
      height: 220,
      child: BarChart(
        BarChartData(
          maxY: 100,
          gridData: const FlGridData(show: true, drawVerticalLine: false),
          borderData: FlBorderData(show: false),
          titlesData: FlTitlesData(
            topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            leftTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 34,
                getTitlesWidget: (val, _) => Text(
                  '${val.toInt()}%',
                  style: const TextStyle(fontSize: 10, color: AppColors.textSecondary),
                ),
              ),
            ),
            bottomTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 36,
                getTitlesWidget: (val, _) {
                  final idx = val.toInt();
                  if (idx < 0 || idx >= display.length) return const SizedBox.shrink();
                  final lbl = display[idx].label;
                  final short = lbl.length > 10 ? '${lbl.substring(0, 9)}…' : lbl;
                  return Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text(
                      short,
                      style: const TextStyle(fontSize: 10, color: AppColors.textPrimary),
                    ),
                  );
                },
              ),
            ),
          ),
          barGroups: List.generate(display.length, (i) {
            final v = display[i].value.clamp(0.0, 100.0);
            return BarChartGroupData(
              x: i,
              barRods: [
                BarChartRodData(
                  toY: v,
                  width: 22,
                  color: v >= 70
                      ? AppColors.success
                      : (v >= 45 ? AppColors.primaryLight : AppColors.warning),
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(6)),
                ),
              ],
            );
          }),
        ),
      ),
    );
  }
}

class ScoreDonutChart extends StatelessWidget {
  const ScoreDonutChart({
    super.key,
    required this.score,
    required this.label,
    this.color = AppColors.primary,
  });

  final double score;
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final clamped = score.clamp(0.0, 100.0);
    return SizedBox(
      height: 150,
      width: 150,
      child: Stack(
        alignment: Alignment.center,
        children: [
          PieChart(
            PieChartData(
              startDegreeOffset: -90,
              sectionsSpace: 2,
              centerSpaceRadius: 46,
              sections: [
                PieChartSectionData(
                  value: clamped,
                  color: color,
                  radius: 16,
                  showTitle: false,
                ),
                PieChartSectionData(
                  value: (100 - clamped).clamp(0.0, 100.0),
                  color: AppColors.border,
                  radius: 14,
                  showTitle: false,
                ),
              ],
            ),
          ),
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                '${clamped.toStringAsFixed(0)}%',
                style: TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  color: color,
                ),
              ),
              Text(
                label,
                style: const TextStyle(fontSize: 11, color: AppColors.textSecondary),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
