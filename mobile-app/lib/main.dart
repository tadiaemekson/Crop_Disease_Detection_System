import 'package:flutter/material.dart';
import 'package:crop_disease_detector/screens/scan_screen.dart';

void main() {
  runApp(const CropCareApp());
}

class CropCareApp extends StatelessWidget {
  const CropCareApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'CropCare AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.green,
          primary: Colors.green[700],
          secondary: Colors.orange[700],
        ),
        useMaterial3: true,
        fontFamily: 'Roboto',
      ),
      home: const ScanScreen(),
    );
  }
}