import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../config/app_config.dart';
import '../models/models.dart';
import '../providers/shop_provider.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';
import '../widgets/synced_product_image.dart';

class ProductDetailScreen extends StatefulWidget {
  final ProductModel product;
  const ProductDetailScreen({super.key, required this.product});

  @override
  State<ProductDetailScreen> createState() => _ProductDetailScreenState();
}

class _ProductDetailScreenState extends State<ProductDetailScreen> {
  late String _selectedSize;
  late String _selectedColor;
  bool _adding = false;
  List<ProductModel> _similar = [];
  bool _loadingSimilar = true;

  @override
  void initState() {
    super.initState();
    _selectedSize = widget.product.sizes.isNotEmpty ? widget.product.sizes.first : 'M';
    _selectedColor = widget.product.colors.isNotEmpty ? widget.product.colors.first : 'Black';
    _loadSimilar();
  }

  Future<void> _loadSimilar() async {
    try {
      final items = await context.read<ShopProvider>().fetchSimilarProducts(widget.product.id);
      if (mounted) setState(() => _similar = items);
    } catch (_) {
    } finally {
      if (mounted) setState(() => _loadingSimilar = false);
    }
  }

  Future<void> _addToCart() async {
    setState(() => _adding = true);
    try {
      await context.read<ShopProvider>().addToCart(
            productId: widget.product.id,
            size: _selectedSize,
            color: _selectedColor,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Added to shopping cart')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString()), backgroundColor: Colors.red.shade700),
      );
    } finally {
      if (mounted) setState(() => _adding = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.product;

    return Scaffold(
      appBar: AppBar(title: Text(p.name)),
      body: Responsive.centered(
        context,
        maxWidth: 820,
        padding: EdgeInsets.zero,
        child: ListView(
        children: [
          SizedBox(
            height: 290,
            width: double.infinity,
            child: SyncedProductImage(
              imageUrl: p.imageUrl,
              fit: BoxFit.cover,
              fallbackIconSize: 76,
            ),
          ),
          Container(
            padding: const EdgeInsets.all(18),
            decoration: const BoxDecoration(
              color: AppColors.white,
              borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(p.name, style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800)),
                const SizedBox(height: 8),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Rs. ${p.price.toStringAsFixed(0)}',
                      style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                            color: AppColors.orangeDeep,
                            fontWeight: FontWeight.w800,
                          ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                      decoration: BoxDecoration(
                        color: p.stock > 0 ? AppColors.skySoft : Colors.red.shade50,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Row(
                        children: [
                          Icon(
                            p.stock > 0 ? Icons.inventory_rounded : Icons.remove_shopping_cart_rounded,
                            size: 16,
                            color: p.stock > 0 ? AppColors.skyDeep : Colors.red.shade700,
                          ),
                          const SizedBox(width: 6),
                          Text(
                            p.stock > 0 ? '${p.stock} in stock' : 'Out of stock',
                            style: TextStyle(
                              fontWeight: FontWeight.w600,
                              color: p.stock > 0 ? AppColors.skyDeep : Colors.red.shade700,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  children: [
                    Chip(avatar: const Icon(Icons.layers_outlined, size: 16), label: Text(p.categoryName)),
                    Chip(avatar: const Icon(Icons.event_outlined, size: 16), label: Text(p.occasion)),
                    Chip(avatar: const Icon(Icons.style_outlined, size: 16), label: Text(p.style)),
                  ],
                ),
                const SizedBox(height: 14),
                if (p.description.isNotEmpty) ...[
                  Text(p.description, style: const TextStyle(color: AppColors.textMuted, height: 1.45)),
                  const SizedBox(height: 18),
                ],
                const Text('Select Size', style: TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: p.sizes
                      .map((s) => ChoiceChip(
                            label: Text(s),
                            selected: _selectedSize == s,
                            onSelected: (_) => setState(() => _selectedSize = s),
                          ))
                      .toList(),
                ),
                const SizedBox(height: 14),
                const Text('Select Color', style: TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: p.colors
                      .map((c) => ChoiceChip(
                            label: Text(c),
                            selected: _selectedColor == c,
                            onSelected: (_) => setState(() => _selectedColor = c),
                          ))
                      .toList(),
                ),
                const SizedBox(height: 22),
                GradientButton(
                  onPressed: (p.stock > 0 && !_adding) ? _addToCart : null,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(Icons.add_shopping_cart_rounded, size: 20),
                      const SizedBox(width: 8),
                      Text(_adding ? 'Adding...' : 'Add to Cart'),
                    ],
                  ),
                ),
                const SizedBox(height: 26),
                Row(
                  children: [
                    const Icon(Icons.auto_awesome_rounded, color: AppColors.skyDeep, size: 20),
                    const SizedBox(width: 8),
                    Text('AI Similar Garments', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                  ],
                ),
                const SizedBox(height: 12),
                if (_loadingSimilar)
                  const Center(child: CircularProgressIndicator(color: AppColors.orangeDeep))
                else if (_similar.isEmpty)
                  const Text('No similar products available yet.', style: TextStyle(color: AppColors.textMuted))
                else
                  SizedBox(
                    height: 175,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: _similar.length,
                      separatorBuilder: (_, __) => const SizedBox(width: 10),
                      itemBuilder: (ctx, i) {
                        final item = _similar[i];
                        final sImg = AppConfig.resolveImageUrl(item.imageUrl);
                        return SizedBox(
                          width: 140,
                          child: Card(
                            clipBehavior: Clip.antiAlias,
                            child: InkWell(
                              onTap: () => Navigator.pushReplacement(
                                context,
                                MaterialPageRoute(builder: (_) => ProductDetailScreen(product: item)),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Expanded(
                                    child: sImg.isNotEmpty
                                        ? Image.network(sImg, width: double.infinity, fit: BoxFit.cover)
                                        : Container(
                                            color: AppColors.skySoft,
                                            child: const Center(child: Icon(Icons.checkroom_rounded, color: AppColors.skyDeep)),
                                          ),
                                  ),
                                  Padding(
                                    padding: const EdgeInsets.all(8),
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(item.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                        Text('Rs. ${item.price.toStringAsFixed(0)}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: AppColors.orangeDeep)),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                      },
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
      ),
    );
  }
}
