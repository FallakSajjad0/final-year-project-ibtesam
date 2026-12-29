import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/shop_provider.dart';
import '../theme/app_animations.dart';
import '../theme/app_theme.dart';
import '../theme/responsive.dart';
import 'ai_stylist_screen.dart';
import 'cart_screen.dart';
import 'catalog_screen.dart';
import 'orders_profile_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;

  final _pages = const [
    CatalogScreen(),
    AiStylistScreen(),
    CartScreen(),
    OrdersProfileScreen(),
  ];

  static const _destinations = [
    (Icons.storefront_outlined, Icons.storefront, 'Shop'),
    (Icons.auto_awesome_outlined, Icons.auto_awesome, 'AI Stylist'),
    (Icons.shopping_cart_outlined, Icons.shopping_cart, 'Cart'),
    (Icons.person_outline, Icons.person, 'Orders'),
  ];

  Widget _cartIcon(bool selected, int cartCount) {
    final icon = Icon(selected ? Icons.shopping_cart : Icons.shopping_cart_outlined);
    return Badge(
      isLabelVisible: cartCount > 0,
      label: Text('$cartCount'),
      backgroundColor: AppColors.orangeDeep,
      child: icon,
    );
  }

  NavigationRailDestination _railDestination(int i, int cartCount) {
    final d = _destinations[i];
    return NavigationRailDestination(
      icon: i == 2 ? _cartIcon(false, cartCount) : Icon(d.$1),
      selectedIcon: i == 2 ? _cartIcon(true, cartCount) : Icon(d.$2),
      label: Text(d.$3),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cartCount = context.watch<ShopProvider>().cartItemCount;
    final wide = Responsive.width(context) >= 900;

    final content = FadeSlideIn(
      key: ValueKey('page_$_index'),
      duration: const Duration(milliseconds: 280),
      offsetY: 8,
      child: IndexedStack(index: _index, children: _pages),
    );

    return Scaffold(
      backgroundColor: AppColors.white,
      body: wide
          ? Row(
              children: [
                NavigationRail(
                  selectedIndex: _index,
                  onDestinationSelected: (i) => setState(() => _index = i),
                  backgroundColor: AppColors.white,
                  selectedIconTheme: const IconThemeData(color: AppColors.orangeDeep),
                  unselectedIconTheme: const IconThemeData(color: AppColors.textMuted),
                  selectedLabelTextStyle: const TextStyle(
                    color: AppColors.orangeDeep,
                    fontWeight: FontWeight.w700,
                    fontSize: 12,
                  ),
                  unselectedLabelTextStyle: const TextStyle(
                    color: AppColors.textMuted,
                    fontSize: 12,
                  ),
                  indicatorColor: AppColors.orangeSoft,
                  labelType: NavigationRailLabelType.all,
                  minWidth: 92,
                  destinations: List.generate(
                    _destinations.length,
                    (i) => _railDestination(i, cartCount),
                  ),
                ),
                const VerticalDivider(width: 1, thickness: 1, color: AppColors.surfaceBorder),
                Expanded(child: content),
              ],
            )
          : content,
      bottomNavigationBar: wide
          ? null
          : AnimatedContainer(
              duration: const Duration(milliseconds: 250),
              decoration: const BoxDecoration(
                color: AppColors.white,
                border: Border(top: BorderSide(color: AppColors.surfaceBorder)),
              ),
              child: NavigationBar(
                height: 68,
                selectedIndex: _index,
                onDestinationSelected: (i) => setState(() => _index = i),
                backgroundColor: AppColors.white,
                indicatorColor: AppColors.orangeSoft,
                destinations: [
                  for (var i = 0; i < _destinations.length; i++)
                    NavigationDestination(
                      icon: i == 2 ? _cartIcon(false, cartCount) : Icon(_destinations[i].$1),
                      selectedIcon:
                          i == 2 ? _cartIcon(true, cartCount) : Icon(_destinations[i].$2),
                      label: _destinations[i].$3,
                    ),
                ],
              ),
            ),
    );
  }
}
