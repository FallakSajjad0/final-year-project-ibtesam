import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/models.dart';
import '../providers/shop_provider.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';
import 'product_detail_screen.dart';

class AiStylistScreen extends StatefulWidget {
  const AiStylistScreen({super.key});

  @override
  State<AiStylistScreen> createState() => _AiStylistScreenState();
}

class _AiStylistScreenState extends State<AiStylistScreen> with SingleTickerProviderStateMixin {
  late TabController _tabCtrl;

  String _category = '';
  String _occasion = '';
  String _color = '';
  final _minBudgetCtrl = TextEditingController();
  final _maxBudgetCtrl = TextEditingController();
  bool _loadingRecs = false;

  final _chatCtrl = TextEditingController();
  final List<_ChatMessage> _messages = [];
  bool _sendingChat = false;

  @override
  void initState() {
    super.initState();
    _tabCtrl = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabCtrl.dispose();
    _minBudgetCtrl.dispose();
    _maxBudgetCtrl.dispose();
    _chatCtrl.dispose();
    super.dispose();
  }

  Future<void> _getRecommendations() async {
    setState(() => _loadingRecs = true);
    try {
      await context.read<ShopProvider>().fetchRecommendations(
            category: _category,
            occasion: _occasion,
            color: _color,
            minBudget: double.tryParse(_minBudgetCtrl.text.trim()),
            maxBudget: double.tryParse(_maxBudgetCtrl.text.trim()),
          );
    } finally {
      if (mounted) setState(() => _loadingRecs = false);
    }
  }

  Future<void> _sendChat() async {
    final text = _chatCtrl.text.trim();
    if (text.isEmpty || _sendingChat) return;
    _chatCtrl.clear();
    setState(() {
      _messages.add(_ChatMessage(isUser: true, text: text));
      _sendingChat = true;
    });

    try {
      final res = await context.read<ShopProvider>().askFashionAssistant(text);
      final recs = (res['recommendations'] as List? ?? [])
          .map((e) => ProductModel.fromJson(e))
          .toList();
      setState(() {
        _messages.add(_ChatMessage(isUser: false, text: res['reply'] ?? '', products: recs));
      });
    } catch (e) {
      setState(() {
        _messages.add(_ChatMessage(isUser: false, text: 'Error: $e'));
      });
    } finally {
      if (mounted) setState(() => _sendingChat = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final shop = context.watch<ShopProvider>();
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.skySoft,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.auto_awesome_rounded, color: AppColors.skyDeep, size: 20),
            ),
            const SizedBox(width: 10),
            const Text('AI Fashion Stylist'),
          ],
        ),
        bottom: TabBar(
          controller: _tabCtrl,
          indicatorColor: AppColors.orangeDeep,
          labelColor: AppColors.orangeDeep,
          unselectedLabelColor: AppColors.textMuted,
          tabs: const [
            Tab(icon: Icon(Icons.auto_awesome_rounded), text: 'Recommendations'),
            Tab(icon: Icon(Icons.chat_bubble_outline_rounded), text: 'Fashion Assistant'),
          ],
        ),
      ),
      body: Responsive.centered(
        context,
        maxWidth: 980,
        padding: EdgeInsets.zero,
        child: TabBarView(
          controller: _tabCtrl,
        children: [
          ListView(
            padding: const EdgeInsets.all(16),
            children: [
              DropdownButtonFormField<String>(
                value: _category,
                decoration: const InputDecoration(
                  labelText: 'Category',
                  prefixIcon: Icon(Icons.layers_outlined),
                ),
                items: [
                  const DropdownMenuItem(value: '', child: Text('Any Category')),
                  ...shop.categories.map((c) => DropdownMenuItem(value: c.name, child: Text(c.name))),
                ],
                onChanged: (v) => setState(() => _category = v ?? ''),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _occasion,
                decoration: const InputDecoration(
                  labelText: 'Occasion',
                  prefixIcon: Icon(Icons.event_outlined),
                ),
                items: [
                  const DropdownMenuItem(value: '', child: Text('Any Occasion')),
                  ...shop.availableOccasions.map((o) => DropdownMenuItem(value: o, child: Text(o))),
                ],
                onChanged: (v) => setState(() => _occasion = v ?? ''),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _color,
                decoration: const InputDecoration(
                  labelText: 'Preferred Color',
                  prefixIcon: Icon(Icons.palette_outlined),
                ),
                items: [
                  const DropdownMenuItem(value: '', child: Text('Any Color')),
                  ...shop.availableColors.map((c) => DropdownMenuItem(value: c, child: Text(c))),
                ],
                onChanged: (v) => setState(() => _color = v ?? ''),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _minBudgetCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Min Budget (Rs.)'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextField(
                      controller: _maxBudgetCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Max Budget (Rs.)'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 18),
              GradientButton(
                onPressed: _loadingRecs ? null : _getRecommendations,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(Icons.auto_awesome_rounded, size: 19),
                    const SizedBox(width: 8),
                    Text(_loadingRecs ? 'Finding Matches...' : 'Get AI Recommendations'),
                  ],
                ),
              ),
              const SizedBox(height: 22),
              if (shop.recommendations.isNotEmpty) ...[
                Text('Top Matches', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
                const SizedBox(height: 10),
                ...shop.recommendations.map(
                  (p) => Card(
                    margin: const EdgeInsets.only(bottom: 10),
                    child: ListTile(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                      title: Text(p.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                      subtitle: Text('${p.matchReasons.join(' | ')}\nRs. ${p.price.toStringAsFixed(0)}'),
                      isThreeLine: true,
                      trailing: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        decoration: BoxDecoration(
                          gradient: AppGradients.warmSunrise,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          '${p.matchScore ?? 0}%',
                          style: const TextStyle(color: AppColors.white, fontWeight: FontWeight.w700),
                        ),
                      ),
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => ProductDetailScreen(product: p)),
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),

          Column(
            children: [
              Expanded(
                child: _messages.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(28),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                padding: const EdgeInsets.all(18),
                                decoration: const BoxDecoration(
                                  color: AppColors.skySoft,
                                  shape: BoxShape.circle,
                                ),
                                child: const Icon(Icons.assistant_rounded, size: 38, color: AppColors.skyDeep),
                              ),
                              const SizedBox(height: 14),
                              const Text(
                                'Ask your Fashion Assistant',
                                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                              ),
                              const SizedBox(height: 6),
                              const Text(
                                'Try: "Casual black shirt under Rs. 4000"',
                                textAlign: TextAlign.center,
                                style: TextStyle(color: AppColors.textMuted),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.builder(
                        padding: const EdgeInsets.all(14),
                        itemCount: _messages.length,
                        itemBuilder: (ctx, i) {
                          final msg = _messages[i];
                          return Align(
                            alignment: msg.isUser ? Alignment.centerRight : Alignment.centerLeft,
                            child: Container(
                              margin: const EdgeInsets.only(bottom: 10),
                              padding: const EdgeInsets.all(14),
                              constraints: BoxConstraints(maxWidth: MediaQuery.of(ctx).size.width * 0.84),
                              decoration: BoxDecoration(
                                gradient: msg.isUser ? AppGradients.warmSunrise : null,
                                color: msg.isUser ? null : AppColors.white,
                                border: msg.isUser ? null : Border.all(color: AppColors.surfaceBorder),
                                borderRadius: BorderRadius.circular(16),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    msg.text,
                                    style: TextStyle(
                                      color: msg.isUser ? AppColors.white : AppColors.textPrimary,
                                      fontWeight: msg.isUser ? FontWeight.w500 : FontWeight.w400,
                                    ),
                                  ),
                                  if (msg.products.isNotEmpty) ...[
                                    const SizedBox(height: 10),
                                    ...msg.products.map(
                                      (p) => Card(
                                        margin: const EdgeInsets.only(top: 6),
                                        color: AppColors.skySoft.withValues(alpha: 0.45),
                                        child: ListTile(
                                          dense: true,
                                          title: Text(p.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                                          subtitle: Text('Rs. ${p.price.toStringAsFixed(0)} | ${p.occasion}'),
                                          trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.orangeDeep),
                                          onTap: () => Navigator.push(
                                            context,
                                            MaterialPageRoute(builder: (_) => ProductDetailScreen(product: p)),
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
              Container(
                padding: const EdgeInsets.all(12),
                decoration: const BoxDecoration(
                  color: AppColors.white,
                  border: Border(top: BorderSide(color: AppColors.surfaceBorder)),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _chatCtrl,
                        onSubmitted: (_) => _sendChat(),
                        decoration: const InputDecoration(
                          hintText: 'Describe occasion, color, budget...',
                          isDense: true,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Container(
                      decoration: BoxDecoration(
                        gradient: AppGradients.warmSunrise,
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: IconButton(
                        onPressed: _sendingChat ? null : _sendChat,
                        icon: const Icon(Icons.send_rounded, color: AppColors.white),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
      ),
    );
  }
}

class _ChatMessage {
  final bool isUser;
  final String text;
  final List<ProductModel> products;

  _ChatMessage({required this.isUser, required this.text, this.products = const []});
}
