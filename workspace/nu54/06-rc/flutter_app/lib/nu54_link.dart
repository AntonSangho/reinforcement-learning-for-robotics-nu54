import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_reactive_ble/flutter_reactive_ble.dart';
import 'package:permission_handler/permission_handler.dart';

/// 로봇(policy 펌웨어)과의 BLE NUS 연결과 20 Hz 명령 전송.
/// 동작은 `phone_stick/index.html`(웹 썸스틱)과 같다.
///   연결 → 알림 켬 → 0.5 s 뒤 `policy sel 5` → `policy cmd timeout 300` → `policy offset <도>`
///   → `policy vhold on` → `policy vhold vmax <m/s>` (각각 보드 응답 확인) → 50 ms마다 `policy cmd <vel> <yaw>\n`
enum LinkState { idle, scanning, connecting, connected }

class Nu54Link extends ChangeNotifier {
  static final nusService = Uuid.parse('6e400001-b5a3-f393-e0a9-e50e24dcca9e');
  static final nusRx = Uuid.parse('6e400002-b5a3-f393-e0a9-e50e24dcca9e'); // 앱 → 보드
  static final nusTx = Uuid.parse('6e400003-b5a3-f393-e0a9-e50e24dcca9e'); // 보드 → 앱

  static const namePrefix = 'NU54'; // 광고 이름 NU54-BAL
  static const period = Duration(milliseconds: 50); // 20 Hz
  static const timeoutMs = 300; // 앱이 조용해지면 보드가 cmd를 0으로
  static const offsetDeg = -12.5; // 실물 균형점 (RAM 값이라 연결할 때마다 보낸다)
  static const vholdMax = 0.08; // 바깥 속도 PI의 목표 속도 상한 [m/s] (cmd 1 = 이 값, RAM이라 연결할 때마다 보낸다)

  final _ble = FlutterReactiveBle();
  StreamSubscription<DiscoveredDevice>? _scanSub;
  StreamSubscription<ConnectionStateUpdate>? _connSub;
  StreamSubscription<List<int>>? _rxSub;
  Timer? _timer;

  LinkState state = LinkState.idle;
  String message = '연결 안 됨';
  String? deviceId;

  // 스틱: -1..1, y 위 = +
  double stickX = 0, stickY = 0;
  double velMax = 1.0, yawMax = 0.5;
  double yawTrim = 0.01; // 스틱과 무관하게 더하는 요 보정 (정책에 방향 유지가 없어 오른쪽으로 돌아서)
  bool streaming = false;
  int mtu = 23;

  // 통계
  int sent = 0, err = 0;
  String lastErr = '';
  final List<DateTime> _sendTimes = [];

  int _inflight = 0; // 진행 중인 쓰기 수 (한 번에 최대 2개까지 겹쳐 보낸다)
  String _rxText = ''; // 보드가 알림으로 보낸 글자 (에코 확인용)

  /// 현재 보내는 명령값. 스틱 오른쪽 = 오른쪽 회전 = yaw 음수.
  /// `0.0 -`로 음의 0(-0.00)이 나오지 않게 한다.
  (double, double) get cmd => (stickY * velMax, 0.0 - stickX * yawMax + yawTrim);

  int get rate {
    final now = DateTime.now();
    _sendTimes.removeWhere((t) => now.difference(t).inMilliseconds > 1000);
    return _sendTimes.length;
  }

  void _set(String m, [LinkState? s]) {
    message = m;
    if (s != null) state = s;
    notifyListeners();
  }

  Future<bool> _permissions() async {
    final r = await [
      Permission.bluetoothScan,
      Permission.bluetoothConnect,
      Permission.locationWhenInUse,
    ].request();
    // Android 11 이하는 위치, 12 이상은 SCAN+CONNECT가 필요하다 (해당 없는 쪽은 granted로 온다)
    final locOk = r[Permission.locationWhenInUse]?.isGranted ?? false;
    final btOk = (r[Permission.bluetoothScan]?.isGranted ?? false) &&
        (r[Permission.bluetoothConnect]?.isGranted ?? false);
    return locOk || btOk;
  }

  /// 스캔 → `NU54` 이름의 첫 기기에 연결.
  Future<void> connect() async {
    if (state != LinkState.idle) return;
    if (!await _permissions()) {
      _set('블루투스/위치 권한이 필요합니다');
      return;
    }
    _set('NU54-BAL 찾는 중...', LinkState.scanning);
    final found = Completer<DiscoveredDevice?>();
    _scanSub = _ble.scanForDevices(withServices: [], scanMode: ScanMode.lowLatency).listen(
      (d) {
        if (d.name.startsWith(namePrefix) && !found.isCompleted) found.complete(d);
      },
      onError: (e) {
        if (!found.isCompleted) {
          _set('스캔 실패: $e', LinkState.idle);
          found.complete(null);
        }
      },
    );
    final d = await found.future.timeout(const Duration(seconds: 12), onTimeout: () => null);
    await _scanSub?.cancel();
    _scanSub = null;
    if (d == null) {
      if (state == LinkState.scanning) _set('NU54-BAL을 못 찾음 (전원, 위치 서비스 확인)', LinkState.idle);
      return;
    }
    deviceId = d.id;
    _set('연결 중: ${d.name}', LinkState.connecting);
    _connSub = _ble
        .connectToDevice(
          id: d.id,
          servicesWithCharacteristicsToDiscover: {
            nusService: [nusRx, nusTx],
          },
          connectionTimeout: const Duration(seconds: 10),
        )
        .listen(_onConn, onError: (e) {
      _teardown('연결 실패: $e');
    });
  }

  Future<void> _onConn(ConnectionStateUpdate u) async {
    if (u.connectionState == DeviceConnectionState.connected) {
      try {
        // 한 번에 보낼 수 있는 길이를 늘린다 (기본 MTU 23이면 20바이트씩 나눠 쓴다)
        mtu = await _ble.requestMtu(deviceId: u.deviceId, mtu: 247);
      } catch (_) {
        mtu = 23;
      }
      final tx = QualifiedCharacteristic(
          serviceId: nusService, characteristicId: nusTx, deviceId: u.deviceId);
      _rxSub = _ble.subscribeToCharacteristic(tx).listen((b) {
        _rxText += utf8.decode(b, allowMalformed: true);
        if (_rxText.length > 4000) _rxText = _rxText.substring(_rxText.length - 2000);
      }, onError: (_) {});
      _set('연결됨 (MTU $mtu), 설정 보내는 중...', LinkState.connected);
      // 펌웨어는 알림이 켜진 뒤 CLI를 BLE로 옮기고, 그때 수신 큐를 비운다.
      // 구독이 실제로 켜진 시점을 알 수 없어서, 보드의 에코가 돌아올 때까지 재시도한다.
      await Future.delayed(const Duration(milliseconds: 500));
      if (state != LinkState.connected) return;
      // 확인 글자는 에코(보낸 줄)에는 없고 보드 응답에만 있는 것으로 고른다.
      // CLI가 입력을 그대로 되돌려 보내서, 보낸 글자로 확인하면 거부("stop first")돼도 성공으로 보인다.
      // 리셋하면 모델이 sel 2(명령 무시)로 돌아가므로 연결할 때마다 sel 5를 넣는다 (RUN 중이면 거부됨)
      final s = await _sendConfirmed('policy sel 5\n', 'model phase5');
      final a = await _sendConfirmed('policy cmd timeout $timeoutMs\n', 'timeout $timeoutMs ms');
      final off = offsetDeg.toStringAsFixed(1);
      final b = await _sendConfirmed('policy offset $off\n', 'offset $off deg');
      // 바깥 속도 루프: cmd가 목표 속도가 되어 놓으면 멈춤 (없으면 정책이 뒤로 흐른다, 세션 36)
      final c = await _sendConfirmed('policy vhold on\n', 'vhold on,');
      final vm = vholdMax.toStringAsFixed(3);
      final d = await _sendConfirmed('policy vhold vmax $vm\n', 'vmax $vm m/s');
      if (state != LinkState.connected) return;
      sent = 0;
      err = 0;
      _sendTimes.clear();
      _rxText = '';
      streaming = true;
      _timer = Timer.periodic(period, (_) => _tick());
      final failed = [
        if (!s) 'sel 5',
        if (!a) 'timeout',
        if (!b) 'offset',
        if (!c) 'vhold',
        if (!d) 'vmax',
      ];
      _set(failed.isEmpty
          ? '연결됨: 전송 중 (20 Hz)'
          : '설정 실패: ${failed.join(', ')} → 로봇 정지 후 다시 연결');
    } else if (u.connectionState == DeviceConnectionState.disconnected) {
      _teardown('끊김');
    }
  }

  Future<void> _write(String line) async {
    final id = deviceId;
    if (id == null) return;
    final ch = QualifiedCharacteristic(
        serviceId: nusService, characteristicId: nusRx, deviceId: id);
    final data = utf8.encode(line);
    final chunk = mtu - 3;
    for (var i = 0; i < data.length; i += chunk) {
      final end = (i + chunk < data.length) ? i + chunk : data.length;
      await _ble.writeCharacteristicWithoutResponse(ch, value: data.sublist(i, end));
    }
  }

  /// 한 번만 보내는 명령. 진행 중인 쓰기가 끝나길 잠깐 기다린다.
  Future<bool> sendNow(String line) async {
    for (var i = 0; i < 40 && _inflight > 0; i++) {
      await Future.delayed(const Duration(milliseconds: 5));
    }
    _inflight++;
    try {
      await _write(line);
      return true;
    } catch (e) {
      err++;
      lastErr = '$e';
      return false;
    } finally {
      _inflight--;
    }
  }

  /// 보내고, 보드가 [expect]를 포함한 글자(에코)를 돌려줄 때까지 최대 4번 재시도.
  Future<bool> _sendConfirmed(String line, String expect) async {
    for (var k = 0; k < 4; k++) {
      _rxText = '';
      await sendNow(line);
      for (var i = 0; i < 40; i++) {
        if (_rxText.contains(expect)) return true;
        await Future.delayed(const Duration(milliseconds: 10));
      }
    }
    return false;
  }

  Future<void> _tick() async {
    if (!streaming || state != LinkState.connected) return;
    if (_inflight >= 2) return; // 쓰기가 밀리면 이번 틱은 건너뜀
    final (v, y) = cmd;
    _inflight++;
    try {
      await _write('policy cmd ${v.toStringAsFixed(2)} ${y.toStringAsFixed(2)}\n');
      sent++;
      _sendTimes.add(DateTime.now());
    } catch (e) {
      err++;
      lastErr = '$e';
    } finally {
      _inflight--;
    }
    // 보드가 cmd를 안 쓰는 모델이면 (sel 5가 아님) 화면에 알린다
    if (_rxText.contains('ignored by this model')) {
      _rxText = '';
      message = '보드가 명령을 무시함 (sel 5 아님) → 로봇 정지 후 다시 연결';
    } else if (_rxText.length > 1000) {
      _rxText = _rxText.substring(_rxText.length - 100); // 알림 경계에서 잘린 글자를 남긴다
    }
    notifyListeners();
  }

  void setStick(double x, double y) {
    stickX = x;
    stickY = y;
    notifyListeners();
  }

  void setVelMax(double v) {
    velMax = v;
    notifyListeners();
  }

  void setYawTrim(double v) {
    yawTrim = v;
    notifyListeners();
  }

  void setYawMax(double v) {
    yawMax = v;
    notifyListeners();
  }

  /// 정책 정지 (STOP 버튼). 모터가 꺼지므로 로봇은 넘어진다 → 손을 가까이.
  Future<void> stopPolicy() async {
    setStick(0, 0);
    await sendNow('policy stop\n');
  }

  /// 넘어진 뒤 safety 잠금을 푼다 (이걸 해야 로봇 버튼으로 다시 시작된다). 모터는 켜지 않는다.
  Future<void> resetSafety() async {
    final ok = await sendNow('safety reset\n');
    _set(ok ? 'safety reset 보냄 (로봇을 세워 버튼으로 시작)' : 'safety reset 전송 실패');
  }

  /// 앱이 가려지면 전송을 끄고 스틱을 0으로 (보드는 cmd timeout으로 0이 된다).
  void pauseStream() {
    if (streaming) {
      streaming = false;
      setStick(0, 0);
      _set('백그라운드: 전송 멈춤');
    }
  }

  void resumeStream() {
    if (state == LinkState.connected && !streaming) {
      streaming = true;
      _set('연결됨: 전송 중 (20 Hz)');
    }
  }

  Future<void> disconnect() async {
    _teardown('연결 끊음');
  }

  void _teardown(String m) {
    _timer?.cancel();
    _timer = null;
    _rxSub?.cancel();
    _rxSub = null;
    _scanSub?.cancel();
    _scanSub = null;
    _connSub?.cancel();
    _connSub = null;
    streaming = false;
    deviceId = null;
    stickX = stickY = 0;
    _set(m, LinkState.idle);
  }

  @override
  void dispose() {
    _teardown('종료');
    super.dispose();
  }
}
