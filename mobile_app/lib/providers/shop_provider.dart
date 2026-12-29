import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/models.dart';
import '../services/api_service.dart';
import '../services/image_sync_service.dart';

class ShopProvider extends ChangeNotifier {
  final ApiService api;

  List<CategoryModel> categories = [];
  List<ProductModel> products = [];
  List<String> availableOccasions = [];
  List<String> availableColors = [];
  List<CartItemModel> cartItems = [];
  double cartTotal = 0.0;
  List<OrderModel> orders = [];
  List<ProductModel> recommendations = [];
  bool loadingProducts = false;
  bool loadingCart = false;
  bool syncingMedia = false;
  int syncedImagesCount = 0;
  int totalImagesToSync = 0;
  String? errorMessage;

  ShopProvider(this.api);

  int get cartItemCount => cartItems.fold(0, (sum, item) => sum + item.quantity);

  Future<void> loadCategories() async {
    final data = await api.get('/api/categories');
    categories = (data['categories'] as List? ?? [])
        .map((e) => CategoryModel.fromJson(e))
        .toList();
    notifyListeners();
  }

  Future<void> loadProducts({
    String? query,
    int? categoryId,
    String? occasion,
    String? color,
    double? maxPrice,
  }) async {
    loadingProducts = true;
    errorMessage = null;
    notifyListeners();
    try {
      final params = <String, String>{};
      if (query != null && query.isNotEmpty) params['q'] = query;
      if (categoryId != null) params['category_id'] = categoryId.toString();
      if (occasion != null && occasion.isNotEmpty) params['occasion'] = occasion;
      if (color != null && color.isNotEmpty) params['color'] = color;
      if (maxPrice != null) params['max_price'] = maxPrice.toString();

      final data = await api.get('/api/products', query: params);
      products = (data['products'] as List? ?? [])
          .map((e) => ProductModel.fromJson(e))
          .toList();
      final filters = data['filters'] as Map<String, dynamic>? ?? {};
      availableOccasions = List<String>.from(filters['occasions'] ?? const []);
      availableColors = List<String>.from(filters['colors'] ?? const []);

      // Trigger throttled background thumbnail sync (6 concurrent workers)
      _syncThumbnailsInBackground(products);
    } catch (e) {
      errorMessage = e.toString();
    } finally {
      loadingProducts = false;
      notifyListeners();
    }
  }

  Future<void> _syncThumbnailsInBackground(List<ProductModel> items) async {
    final urls = items
        .map((p) => p.thumbnailUrl.isNotEmpty ? p.thumbnailUrl : p.imageUrl)
        .where((u) => u.isNotEmpty)
        .toList();
    if (urls.isEmpty) return;

    syncingMedia = true;
    syncedImagesCount = 0;
    totalImagesToSync = urls.length;
    notifyListeners();

    await ImageSyncService.instance.syncBatch(
      urls,
      onProgress: (done, total) {
        syncedImagesCount = done;
        totalImagesToSync = total;
        notifyListeners();
      },
    );

    syncingMedia = false;
    notifyListeners();
  }

  /// Incremental catalog sync using /api/sync/catalog?since=<ISO8601>.
  Future<void> syncCatalogIncremental() async {
    final prefs = await SharedPreferences.getInstance();
    final lastSync = prefs.getString('catalog_last_sync_at');
    final query = <String, String>{'limit': '100'};
    if (lastSync != null && lastSync.isNotEmpty) {
      query['since'] = lastSync;
    }

    final data = await api.get('/api/sync/catalog', query: query);
    categories = (data['categories'] as List? ?? [])
        .map((e) => CategoryModel.fromJson(e))
        .toList();
    final syncedProducts = (data['products'] as List? ?? [])
        .map((e) => ProductModel.fromJson(e))
        .toList();

    if (syncedProducts.isNotEmpty) {
      final byId = {for (final p in products) p.id: p};
      for (final p in syncedProducts) {
        byId[p.id] = p;
      }
      products = byId.values.toList();
      _syncThumbnailsInBackground(syncedProducts);
    }

    final serverTime = data['server_time']?.toString();
    if (serverTime != null && serverTime.isNotEmpty) {
      await prefs.setString('catalog_last_sync_at', serverTime);
    }
    notifyListeners();
  }

  Future<List<ProductModel>> fetchSimilarProducts(int productId) async {
    final data = await api.get('/api/recommendations/similar/$productId');
    return (data['similar_products'] as List? ?? [])
        .map((e) => ProductModel.fromJson(e))
        .toList();
  }

  Future<void> fetchRecommendations({
    String category = '',
    String occasion = '',
    String color = '',
    double? minBudget,
    double? maxBudget,
  }) async {
    final data = await api.post('/api/recommendations', {
      'category': category,
      'occasion': occasion,
      'color': color,
      'min_budget': minBudget,
      'max_budget': maxBudget,
    });
    recommendations = (data['recommendations'] as List? ?? [])
        .map((e) => ProductModel.fromJson(e))
        .toList();
    notifyListeners();
  }

  Future<Map<String, dynamic>> askFashionAssistant(String message) async {
    return api.post('/api/assistant/chat', {'message': message});
  }

  Future<void> loadCart() async {
    loadingCart = true;
    notifyListeners();
    try {
      final data = await api.get('/api/cart');
      cartItems = (data['items'] as List? ?? [])
          .map((e) => CartItemModel.fromJson(e))
          .toList();
      cartTotal = (data['total'] ?? 0).toDouble();
    } finally {
      loadingCart = false;
      notifyListeners();
    }
  }

  Future<void> addToCart({
    required int productId,
    required String size,
    required String color,
    int quantity = 1,
  }) async {
    final data = await api.post('/api/cart', {
      'product_id': productId,
      'size': size,
      'color': color,
      'quantity': quantity,
    });
    cartItems = (data['items'] as List? ?? [])
        .map((e) => CartItemModel.fromJson(e))
        .toList();
    cartTotal = (data['total'] ?? 0).toDouble();
    notifyListeners();
  }

  Future<void> updateCartQuantity(int itemId, int quantity) async {
    final data = await api.put('/api/cart/$itemId', {'quantity': quantity});
    cartItems = (data['items'] as List? ?? [])
        .map((e) => CartItemModel.fromJson(e))
        .toList();
    cartTotal = (data['total'] ?? 0).toDouble();
    notifyListeners();
  }

  Future<void> removeCartItem(int itemId) async {
    final data = await api.delete('/api/cart/$itemId');
    cartItems = (data['items'] as List? ?? [])
        .map((e) => CartItemModel.fromJson(e))
        .toList();
    cartTotal = (data['total'] ?? 0).toDouble();
    notifyListeners();
  }

  Future<OrderModel> placeOrder({
    required String shippingAddress,
    required String phone,
    required String paymentMethod,
    String notes = '',
  }) async {
    final data = await api.post('/api/orders', {
      'shipping_address': shippingAddress,
      'phone': phone,
      'payment_method': paymentMethod,
      'notes': notes,
    });
    final order = OrderModel.fromJson(data['order']);
    cartItems = [];
    cartTotal = 0.0;
    await loadOrders();
    await loadProducts();
    return order;
  }

  Future<void> loadOrders() async {
    final data = await api.get('/api/orders');
    orders = (data['orders'] as List? ?? [])
        .map((e) => OrderModel.fromJson(e))
        .toList();
    notifyListeners();
  }
}
