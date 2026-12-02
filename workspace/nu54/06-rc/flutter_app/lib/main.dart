import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'nu54_link.dart';

/// pubspec.yaml의 version과 같게 유지한다 (화면 하단에 표시).
const appVersion = '1.2.0+3';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  runApp(const RcApp());
}

class RcApp extends StatelessWidget {
  const RcApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'NU54 RC',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        scaffoldBackgroundColor: const Color(0xFF111111),
      ),
      home: const StickPage(),
    );
  }
}

class StickPage extends StatefulWidget {
  const StickPage({super.key});

  @override
  State<StickPage> createState() => _StickPageState();
}

class _StickPageState extends State<StickPage> with WidgetsBindingObserver {
  final link = Nu54Link();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    link.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    link.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState s) {
    // 화면이 꺼지거나 다른 앱으로 가면 전송을 끈다 (보드는 cmd timeout으로 0)
    if (s == AppLifecycleState.resumed) {
      link.resumeStream();
    } else {
      link.pauseStream();
    }
  }

  @override
  Widget build(BuildContext context) {
    final connected = link.state == LinkState.connected;
    final busy = link.state == LinkState.scanning || link.state == LinkState.connecting;
    final (v, y) = link.cmd;
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(
                    child: FilledButton(
                      onPressed: busy ? null : (connected ? link.disconnect : link.connect),
                      style: FilledButton.styleFrom(
                        minimumSize: const Size.fromHeight(52),
                        backgroundColor: connected ? const Color(0xFF22AA66) : null,
                      ),
                      child: Text(connected ? '끊기' : (busy ? '연결 중...' : '연결')),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: FilledButton(
                      onPressed: connected ? link.resetSafety : null,
                      style: FilledButton.styleFrom(
                        minimumSize: const Size.fromHeight(52),
                        backgroundColor: const Color(0xFF3366AA),
                      ),
                      child: const Text('RESET', style: TextStyle(fontWeight: FontWeight.bold)),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: FilledButton(
                      onPressed: connected ? link.stopPolicy : null,
                      style: FilledButton.styleFrom(
                        minimumSize: const Size.fromHeight(52),
                        backgroundColor: const Color(0xFFCC2222),
                      ),
                      child: const Text('STOP', style: TextStyle(fontWeight: FontWeight.bold)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Text(link.message, style: const TextStyle(color: Colors.white60)),
              const SizedBox(height: 8),
              _slider('vel 최대', link.velMax, link.setVelMax),
              _slider('yaw 최대', link.yawMax, link.setYawMax),
              _slider('yaw 보정', link.yawTrim, link.setYawTrim, min: -0.2, max: 0.2, divisions: 40),
              const Spacer(),
              Text(
                'vel ${v.toStringAsFixed(2)}   yaw ${y.toStringAsFixed(2)}',
                style: const TextStyle(fontSize: 22, fontFamily: 'monospace'),
              ),
              const SizedBox(height: 12),
              Thumbstick(onChanged: link.setStick),
              const Spacer(),
              Text(
                connected
                    ? 'rate ${link.rate} Hz   sent ${link.sent}   err ${link.err}'
                    : '',
                style: const TextStyle(fontSize: 13, fontFamily: 'monospace', color: Color(0xFF99CC99)),
              ),
              const SizedBox(height: 4),
              const Text(
                'NU54 RC v$appVersion',
                style: TextStyle(fontSize: 12, color: Colors.white38),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _slider(String label, double value, ValueChanged<double> onChanged,
      {double min = 0, double max = 1, int divisions = 20}) {
    return Row(
      children: [
        SizedBox(width: 72, child: Text(label)),
        Expanded(
          child: Slider(value: value, min: min, max: max, divisions: divisions, onChanged: onChanged),
        ),
        SizedBox(width: 40, child: Text(value.toStringAsFixed(2))),
      ],
    );
  }
}

/// 원형 썸스틱. 손을 떼면 0으로 돌아온다. 값은 -1..1, y는 위가 +.
class Thumbstick extends StatefulWidget {
  const Thumbstick({super.key, required this.onChanged, this.size = 280});

  final void Function(double x, double y) onChanged;
  final double size;

  @override
  State<Thumbstick> createState() => _ThumbstickState();
}

class _ThumbstickState extends State<Thumbstick> {
  Offset _v = Offset.zero; // x 오른쪽 +, y 위 +

  void _update(Offset local) {
    final r = widget.size / 2;
    const knob = 45.0;
    var x = (local.dx - r) / (r - knob);
    var y = -(local.dy - r) / (r - knob);
    final m = Offset(x, y).distance;
    if (m > 1) {
      x /= m;
      y /= m;
    }
    setState(() => _v = Offset(x, y));
    widget.onChanged(x, y);
  }

  void _release() {
    setState(() => _v = Offset.zero);
    widget.onChanged(0, 0);
  }

  @override
  Widget build(BuildContext context) {
    final r = widget.size / 2;
    const knob = 45.0;
    return Listener(
      onPointerDown: (e) => _update(e.localPosition),
      onPointerMove: (e) => _update(e.localPosition),
      onPointerUp: (_) => _release(),
      onPointerCancel: (_) => _release(),
      child: Container(
        width: widget.size,
        height: widget.size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: const Color(0xFF222233),
          border: Border.all(color: const Color(0xFF444466), width: 2),
        ),
        child: Stack(
          children: [
            Positioned(
              left: r - knob + _v.dx * (r - knob),
              top: r - knob - _v.dy * (r - knob),
              child: Container(
                width: knob * 2,
                height: knob * 2,
                decoration: const BoxDecoration(shape: BoxShape.circle, color: Color(0xFF5588AA)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
