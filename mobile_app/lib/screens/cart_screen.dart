import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../providers/shop_provider.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key});

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ShopProvider>().loadCart();
    });
  }

  void _openCheckoutDialog() {
    final user = context.read<AuthProvider>().user;
    final addrCtrl = TextEditingController(text: user?.address ?? '');
    final phoneCtrl = TextEditingController(text: user?.phone ?? '');
    String paymentMethod = 'Cash on Delivery';
    bool placing = false;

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
                  const Icon(Icons.shopping_bag_rounded, color: AppColors.orangeDeep),
                  const SizedBox(width: 8),
                  Text('Checkout', style: Theme.of(ctx).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
                ],
              ),
              const SizedBox(height: 16),
              TextField(
                controller: addrCtrl,
                decoration: const InputDecoration(
                  labelText: 'Shipping Address',
                  prefixIcon: Icon(Icons.location_on_outlined),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: phoneCtrl,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(
                  labelText: 'Phone Number',
                  prefixIcon: Icon(Icons.phone_outlined),
                ),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: paymentMethod,
                decoration: const InputDecoration(
                  labelText: 'Payment Method',
                  prefixIcon: Icon(Icons.payments_outlined),
                ),
                items: const [
                  DropdownMenuItem(value: 'Cash on Delivery', child: Text('Cash on Delivery')),
                  DropdownMenuItem(value: 'Card (Simulated)', child: Text('Card (Simulated)')),
                ],
                onChanged: (v) => setModalState(() => paymentMethod = v ?? 'Cash on Delivery'),
              ),
              const SizedBox(height: 20),
              GradientButton(
                onPressed: placing
                    ? null
                    : () async {
                        setModalState(() => placing = true);
                        try {
                          final order = await context.read<ShopProvider>().placeOrder(
                                shippingAddress: addrCtrl.text.trim(),
                                phone: phoneCtrl.text.trim(),
                                paymentMethod: paymentMethod,
                              );
                          if (!ctx.mounted) return;
                          Navigator.pop(ctx);
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text('Order #${order.id} placed successfully!')),
                          );
                        } catch (e) {
                          setModalState(() => placing = false);
                          if (!ctx.mounted) return;
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(e.toString()), backgroundColor: Colors.red.shade700),
                          );
                        }
                      },
                child: Text(placing ? 'Placing Order...' : 'Confirm Order'),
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
      appBar: AppBar(title: const Text('Shopping Cart')),
      body: Responsive.centered(
        context,
        maxWidth: 900,
        padding: EdgeInsets.zero,
        child: shop.loadingCart
          ? const Center(child: CircularProgressIndicator(color: AppColors.orangeDeep))
          : shop.cartItems.isEmpty
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        padding: const EdgeInsets.all(20),
                        decoration: const BoxDecoration(
                          color: AppColors.skySoft,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(Icons.shopping_cart_outlined, size: 42, color: AppColors.skyDeep),
                      ),
                      const SizedBox(height: 14),
                      const Text('Your shopping cart is empty', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                      const SizedBox(height: 4),
                      const Text('Browse garments to add items to your bag.', style: TextStyle(color: AppColors.textMuted)),
                    ],
                  ),
                )
              : Column(
                  children: [
                    Expanded(
                      child: ListView.builder(
                        padding: const EdgeInsets.all(14),
                        itemCount: shop.cartItems.length,
                        itemBuilder: (ctx, i) {
                          final item = shop.cartItems[i];
                          return Card(
                            margin: const EdgeInsets.only(bottom: 10),
                            child: ListTile(
                              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                              title: Text(item.product?.name ?? 'Garment', style: const TextStyle(fontWeight: FontWeight.w700)),
                              subtitle: Text(
                                'Size: ${item.size} | Color: ${item.color}\nRs. ${item.subtotal.toStringAsFixed(0)}',
                                style: const TextStyle(color: AppColors.textMuted),
                              ),
                              isThreeLine: true,
                              trailing: Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  IconButton(
                                    icon: const Icon(Icons.remove_circle_outline_rounded, color: AppColors.skyDeep),
                                    onPressed: () => shop.updateCartQuantity(item.id, item.quantity - 1),
                                  ),
                                  Text('${item.quantity}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                                  IconButton(
                                    icon: const Icon(Icons.add_circle_outline_rounded, color: AppColors.orangeDeep),
                                    onPressed: () async {
                                      try {
                                        await shop.updateCartQuantity(item.id, item.quantity + 1);
                                      } catch (e) {
                                        if (!context.mounted) return;
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          SnackBar(content: Text(e.toString()), backgroundColor: Colors.red.shade700),
                                        );
                                      }
                                    },
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: const BoxDecoration(
                        color: AppColors.white,
                        border: Border(top: BorderSide(color: AppColors.surfaceBorder)),
                      ),
                      child: Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text('Total Amount', style: TextStyle(color: AppColors.textMuted, fontSize: 12)),
                                Text(
                                  'Rs. ${shop.cartTotal.toStringAsFixed(0)}',
                                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                        fontWeight: FontWeight.w800,
                                        color: AppColors.orangeDeep,
                                      ),
                                ),
                              ],
                            ),
                          ),
                          SizedBox(
                            width: 155,
                            child: GradientButton(
                              height: 48,
                              onPressed: _openCheckoutDialog,
                              child: const Text('Checkout'),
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
