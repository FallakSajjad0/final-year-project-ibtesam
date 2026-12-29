import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../providers/shop_provider.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';

class OrdersProfileScreen extends StatefulWidget {
  const OrdersProfileScreen({super.key});

  @override
  State<OrdersProfileScreen> createState() => _OrdersProfileScreenState();
}

class _OrdersProfileScreenState extends State<OrdersProfileScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ShopProvider>().loadOrders();
    });
  }

  void _editProfile() {
    final auth = context.read<AuthProvider>();
    final nameCtrl = TextEditingController(text: auth.user?.name ?? '');
    final phoneCtrl = TextEditingController(text: auth.user?.phone ?? '');
    final addrCtrl = TextEditingController(text: auth.user?.address ?? '');

    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Edit Profile'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: nameCtrl, decoration: const InputDecoration(labelText: 'Name')),
            const SizedBox(height: 10),
            TextField(controller: phoneCtrl, decoration: const InputDecoration(labelText: 'Phone')),
            const SizedBox(height: 10),
            TextField(controller: addrCtrl, decoration: const InputDecoration(labelText: 'Address')),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(
            onPressed: () async {
              await auth.updateProfile(
                name: nameCtrl.text.trim(),
                phone: phoneCtrl.text.trim(),
                address: addrCtrl.text.trim(),
              );
              if (ctx.mounted) Navigator.pop(ctx);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final shop = context.watch<ShopProvider>();
    final user = auth.user;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Orders & Profile'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout_rounded, color: AppColors.orangeDeep),
            tooltip: 'Sign Out',
            onPressed: () => auth.logout(),
          ),
        ],
      ),
      body: Responsive.centered(
        context,
        maxWidth: 900,
        padding: EdgeInsets.zero,
        child: RefreshIndicator(
          color: AppColors.orangeDeep,
          onRefresh: () => shop.loadOrders(),
          child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (user != null)
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  gradient: AppGradients.heroBanner,
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: AppColors.surfaceBorder),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 52,
                      height: 52,
                      decoration: const BoxDecoration(
                        gradient: AppGradients.warmSunrise,
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.person_rounded, color: AppColors.white, size: 28),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(user.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                          const SizedBox(height: 2),
                          Text(user.email, style: const TextStyle(color: AppColors.textMuted, fontSize: 13)),
                          const SizedBox(height: 2),
                          Text(
                            '${user.phone.isNotEmpty ? user.phone : "No phone"} | ${user.address.isNotEmpty ? user.address : "No address"}',
                            style: const TextStyle(color: AppColors.textMuted, fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.edit_outlined, color: AppColors.skyDeep),
                      onPressed: _editProfile,
                    ),
                  ],
                ),
              ),
            const SizedBox(height: 22),
            Row(
              children: [
                const Icon(Icons.receipt_long_rounded, color: AppColors.skyDeep, size: 20),
                const SizedBox(width: 8),
                Text('Order History', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
              ],
            ),
            const SizedBox(height: 10),
            if (shop.orders.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 32),
                child: Center(
                  child: Text('You have not placed any orders yet.', style: TextStyle(color: AppColors.textMuted)),
                ),
              )
            else
              ...shop.orders.map(
                (o) => Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: ExpansionTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: AppColors.skySoft,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Icon(Icons.local_shipping_outlined, color: AppColors.skyDeep, size: 20),
                    ),
                    title: Text('Order #${o.id} — Rs. ${o.totalAmount.toStringAsFixed(0)}', style: const TextStyle(fontWeight: FontWeight.w700)),
                    subtitle: Text('${o.status} | ${o.paymentMethod}', style: const TextStyle(color: AppColors.textMuted, fontSize: 12.5)),
                    children: o.items
                        .map(
                          (item) => ListTile(
                            dense: true,
                            title: Text('${item.quantity}x ${item.productName}', style: const TextStyle(fontWeight: FontWeight.w600)),
                            subtitle: Text('Size: ${item.size}, Color: ${item.color}'),
                            trailing: Text('Rs. ${item.subtotal.toStringAsFixed(0)}', style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.orangeDeep)),
                          ),
                        )
                        .toList(),
                  ),
                ),
              ),
          ],
        ),
      ),
      ),
    );
  }
}
