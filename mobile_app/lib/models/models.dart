class UserModel {
  final int id;
  final String name;
  final String email;
  final String phone;
  final String address;
  final String role;

  UserModel({
    required this.id,
    required this.name,
    required this.email,
    required this.phone,
    required this.address,
    required this.role,
  });

  factory UserModel.fromJson(Map<String, dynamic> json) {
    return UserModel(
      id: json['id'] ?? 0,
      name: json['name'] ?? '',
      email: json['email'] ?? '',
      phone: json['phone'] ?? '',
      address: json['address'] ?? '',
      role: json['role'] ?? 'customer',
    );
  }
}

class CategoryModel {
  final int id;
  final String name;
  final String description;
  final int productCount;

  CategoryModel({
    required this.id,
    required this.name,
    required this.description,
    required this.productCount,
  });

  factory CategoryModel.fromJson(Map<String, dynamic> json) {
    return CategoryModel(
      id: json['id'] ?? 0,
      name: json['name'] ?? '',
      description: json['description'] ?? '',
      productCount: json['product_count'] ?? 0,
    );
  }
}

class ProductModel {
  final int id;
  final int categoryId;
  final String categoryName;
  final String name;
  final String description;
  final double price;
  final int stock;
  final List<String> sizes;
  final List<String> colors;
  final String occasion;
  final String style;
  final String imageUrl;
  final String thumbnailUrl;
  final int? matchScore;
  final List<String> matchReasons;

  ProductModel({
    required this.id,
    required this.categoryId,
    required this.categoryName,
    required this.name,
    required this.description,
    required this.price,
    required this.stock,
    required this.sizes,
    required this.colors,
    required this.occasion,
    required this.style,
    required this.imageUrl,
    this.thumbnailUrl = '',
    this.matchScore,
    this.matchReasons = const [],
  });

  factory ProductModel.fromJson(Map<String, dynamic> json) {
    final img = json['image_url'] ?? '';
    return ProductModel(
      id: json['id'] ?? 0,
      categoryId: json['category_id'] ?? 0,
      categoryName: json['category_name'] ?? '',
      name: json['name'] ?? '',
      description: json['description'] ?? '',
      price: (json['price'] ?? 0).toDouble(),
      stock: json['stock'] ?? 0,
      sizes: List<String>.from(json['sizes'] ?? const []),
      colors: List<String>.from(json['colors'] ?? const []),
      occasion: json['occasion'] ?? '',
      style: json['style'] ?? '',
      imageUrl: img,
      thumbnailUrl: (json['thumbnail_url'] ?? img).toString(),
      matchScore: json['match_score'],
      matchReasons: List<String>.from(json['match_reasons'] ?? const []),
    );
  }
}

class CartItemModel {
  final int id;
  final int productId;
  final ProductModel? product;
  final String size;
  final String color;
  final int quantity;
  final double subtotal;

  CartItemModel({
    required this.id,
    required this.productId,
    required this.product,
    required this.size,
    required this.color,
    required this.quantity,
    required this.subtotal,
  });

  factory CartItemModel.fromJson(Map<String, dynamic> json) {
    return CartItemModel(
      id: json['id'] ?? 0,
      productId: json['product_id'] ?? 0,
      product: json['product'] != null ? ProductModel.fromJson(json['product']) : null,
      size: json['size'] ?? 'M',
      color: json['color'] ?? 'Black',
      quantity: json['quantity'] ?? 1,
      subtotal: (json['subtotal'] ?? 0).toDouble(),
    );
  }
}

class OrderItemModel {
  final int id;
  final String productName;
  final double unitPrice;
  final String size;
  final String color;
  final int quantity;
  final double subtotal;

  OrderItemModel({
    required this.id,
    required this.productName,
    required this.unitPrice,
    required this.size,
    required this.color,
    required this.quantity,
    required this.subtotal,
  });

  factory OrderItemModel.fromJson(Map<String, dynamic> json) {
    return OrderItemModel(
      id: json['id'] ?? 0,
      productName: json['product_name'] ?? '',
      unitPrice: (json['unit_price'] ?? 0).toDouble(),
      size: json['size'] ?? '',
      color: json['color'] ?? '',
      quantity: json['quantity'] ?? 0,
      subtotal: (json['subtotal'] ?? 0).toDouble(),
    );
  }
}

class OrderModel {
  final int id;
  final double totalAmount;
  final String status;
  final String paymentMethod;
  final String shippingAddress;
  final String phone;
  final List<OrderItemModel> items;
  final String createdAt;

  OrderModel({
    required this.id,
    required this.totalAmount,
    required this.status,
    required this.paymentMethod,
    required this.shippingAddress,
    required this.phone,
    required this.items,
    required this.createdAt,
  });

  factory OrderModel.fromJson(Map<String, dynamic> json) {
    return OrderModel(
      id: json['id'] ?? 0,
      totalAmount: (json['total_amount'] ?? 0).toDouble(),
      status: json['status'] ?? 'Pending',
      paymentMethod: json['payment_method'] ?? '',
      shippingAddress: json['shipping_address'] ?? '',
      phone: json['phone'] ?? '',
      items: (json['items'] as List? ?? [])
          .map((e) => OrderItemModel.fromJson(e))
          .toList(),
      createdAt: json['created_at'] ?? '',
    );
  }
}
