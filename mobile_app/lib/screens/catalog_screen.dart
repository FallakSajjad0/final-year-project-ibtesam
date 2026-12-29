import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/models.dart';
import '../providers/shop_provider.dart';
import '../theme/app_animations.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';
import '../widgets/synced_product_image.dart';
import 'product_detail_screen.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  final _searchCtrl = TextEditingController();
  int? _selectedCategoryId;
  String? _selectedOccasion;
  String? _selectedColor;
  double? _maxPrice;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final shop = context.read<ShopProvider>();
      shop.loadCategories();
      shop.loadProducts();
    });
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  void _applyFilters() {
    context.read<ShopProvider>().loadProducts(
          query: _searchCtrl.text.trim(),
          categoryId: _selectedCategoryId,
          occasion: _selectedOccasion,
          color: _selectedColor,
          maxPrice: _maxPrice,
        );
  }

  void _openFilterSheet(ShopProvider shop) {
    final maxPriceCtrl = TextEditingController(text: _maxPrice?.toInt().toString() ?? '');
    String? tempOccasion = _selectedOccasion;
    String? tempColor = _selectedColor;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppColors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => Padding(
          padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  const Icon(Icons.tune_rounded, color: AppColors.orangeDeep),
                  const SizedBox(width: 8),
                  Text('Filter Garments', style: Theme.of(ctx).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
                ],
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                value: tempOccasion,
                decoration: const InputDecoration(
                  labelText: 'Occasion',
                  prefixIcon: Icon(Icons.event_outlined),
                ),
                items: [
                  const DropdownMenuItem(value: null, child: Text('All Occasions')),
                  ...shop.availableOccasions.map((o) => DropdownMenuItem(value: o, child: Text(o))),
                ],
                onChanged: (v) => setModalState(() => tempOccasion = v),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: tempColor,
                decoration: const InputDecoration(
                  labelText: 'Color',
                  prefixIcon: Icon(Icons.palette_outlined),
                ),
                items: [
                  const DropdownMenuItem(value: null, child: Text('All Colors')),
                  ...shop.availableColors.map((c) => DropdownMenuItem(value: c, child: Text(c))),
                ],
                onChanged: (v) => setModalState(() => tempColor = v),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: maxPriceCtrl,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(
                  labelText: 'Max Budget (Rs.)',
                  prefixIcon: Icon(Icons.payments_outlined),
                ),
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                      ),
                      onPressed: () {
                        setState(() {
                          _selectedOccasion = null;
                          _selectedColor = null;
                          _maxPrice = null;
                        });
                        Navigator.pop(ctx);
                        _applyFilters();
                      },
                      child: const Text('Reset'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: GradientButton(
                      height: 48,
                      onPressed: () {
                        setState(() {
                          _selectedOccasion = tempOccasion;
                          _selectedColor = tempColor;
                          _maxPrice = double.tryParse(maxPriceCtrl.text.trim());
                        });
                        Navigator.pop(ctx);
                        _applyFilters();
                      },
                      child: const Text('Apply Filters'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final shop = context.watch<ShopProvider>();
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                gradient: AppGradients.warmSunrise,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.checkroom_rounded, size: 19, color: AppColors.white),
            ),
            const SizedBox(width: 10),
            const Text('RG Garments'),
          ],
        ),
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 12),
            decoration: BoxDecoration(
              color: AppColors.skySoft,
              borderRadius: BorderRadius.circular(12),
            ),
            child: IconButton(
              icon: const Icon(Icons.tune_rounded, color: AppColors.skyDeep),
              tooltip: 'Filter',
              onPressed: () => _openFilterSheet(shop),
            ),
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppColors.orangeDeep,
        onRefresh: () async {
          await shop.loadCategories();
          _applyFilters();
        },
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
              child: TextField(
                controller: _searchCtrl,
                textInputAction: TextInputAction.search,
                onSubmitted: (_) => _applyFilters(),
                decoration: InputDecoration(
                  hintText: 'Search shirts, kurtas, jackets...',
                  prefixIcon: const Icon(Icons.search_rounded, color: AppColors.skyDeep),
                  suffixIcon: _searchCtrl.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.close_rounded),
                          onPressed: () {
                            _searchCtrl.clear();
                            _applyFilters();
                          },
                        )
                      : null,
                ),
              ),
            ),
            if (shop.categories.isNotEmpty)
              SizedBox(
                height: 44,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  children: [
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                      child: ChoiceChip(
                        label: const Text('All'),
                        selected: _selectedCategoryId == null,
                        onSelected: (_) {
                          setState(() => _selectedCategoryId = null);
                          _applyFilters();
                        },
                      ),
                    ),
                    ...shop.categories.map(
                      (cat) => Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4),
                        child: ChoiceChip(
                          label: Text(cat.name),
                          selected: _selectedCategoryId == cat.id,
                          onSelected: (_) {
                            setState(() => _selectedCategoryId = cat.id);
                            _applyFilters();
                          },
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            const SizedBox(height: 8),
            if (shop.syncingMedia && shop.totalImagesToSync > 0)
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'Syncing product images...',
                          style: TextStyle(fontSize: 11.5, color: AppColors.skyDeep, fontWeight: FontWeight.w600),
                        ),
                        Text(
                          '${shop.syncedImagesCount}/${shop.totalImagesToSync}',
                          style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    LinearProgressIndicator(
                      value: shop.syncedImagesCount / shop.totalImagesToSync,
                      minHeight: 3,
                      backgroundColor: AppColors.skySoft,
                      color: AppColors.orangeDeep,
                    ),
                  ],
                ),
              ),
            Expanded(
              child: shop.loadingProducts
                  ? const Center(child: CircularProgressIndicator(color: AppColors.orangeDeep))
                  : shop.errorMessage != null
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(Icons.cloud_off_rounded, size: 48, color: AppColors.skyDeep),
                                const SizedBox(height: 12),
                                Text(shop.errorMessage!, textAlign: TextAlign.center),
                                const SizedBox(height: 14),
                                FilledButton.icon(
                                  onPressed: _applyFilters,
                                  icon: const Icon(Icons.refresh_rounded),
                                  label: const Text('Retry'),
                                ),
                              ],
                            ),
                          ),
                        )
                      : shop.products.isEmpty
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
                                      child: const Icon(Icons.inventory_2_outlined, size: 40, color: AppColors.skyDeep),
                                    ),
                                    const SizedBox(height: 14),
                                    const Text(
                                      'No garments in catalog yet',
                                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                                    ),
                                    const SizedBox(height: 6),
                                    const Text(
                                      'Add products in the Admin Panel or adjust your search filters.',
                                      textAlign: TextAlign.center,
                                      style: TextStyle(color: AppColors.textMuted),
                                    ),
                                  ],
                                ),
                              ),
                            )
                          : Responsive.centered(
                              context,
                              maxWidth: 1240,
                              padding: EdgeInsets.symmetric(
                                horizontal: Responsive.horizontalPadding(context),
                                vertical: 14,
                              ),
                              child: GridView.builder(
                                padding: EdgeInsets.zero,
                                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                                  crossAxisCount: Responsive.gridCrossAxisCount(context),
                                  childAspectRatio: Responsive.isDesktop(context) ? 0.78 : 0.67,
                                  crossAxisSpacing: 12,
                                  mainAxisSpacing: 12,
                                ),
                                itemCount: shop.products.length,
                                itemBuilder: (ctx, i) => FadeSlideIn(
                                  delay: Duration(milliseconds: (i % 6) * 45),
                                  child: _ProductCard(product: shop.products[i]),
                                ),
                              ),
                            ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ProductCard extends StatelessWidget {
  final ProductModel product;
  const _ProductCard({required this.product});

  @override
  Widget build(BuildContext context) {
    final thumbUrl = product.thumbnailUrl.isNotEmpty ? product.thumbnailUrl : product.imageUrl;
    return PressableScale(
      onTap: () => Navigator.push(
        context,
        SmoothPageRoute(page: ProductDetailScreen(product: product)),
      ),
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
                  SyncedProductImage(
                    imageUrl: thumbUrl,
                    fit: BoxFit.cover,
                    fallbackIconSize: 44,
                  ),
                  Positioned(
                    top: 8,
                    left: 8,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                      decoration: BoxDecoration(
                        color: AppColors.white.withValues(alpha: 0.92),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        product.occasion,
                        style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: AppColors.skyDeep),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    product.name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    product.categoryName,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Rs. ${product.price.toStringAsFixed(0)}',
                        style: const TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 14,
                          color: AppColors.orangeDeep,
                        ),
                      ),
                      Icon(
                        product.stock > 0 ? Icons.check_circle_rounded : Icons.cancel_rounded,
                        size: 16,
                        color: product.stock > 0 ? Colors.green.shade600 : Colors.red.shade600,
                      ),
                    ],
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
