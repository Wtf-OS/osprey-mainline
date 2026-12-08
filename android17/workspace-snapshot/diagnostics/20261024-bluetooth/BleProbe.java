package dev.osprey.bleprobe;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.le.*;
import android.util.Log;
import android.widget.TextView;
import java.util.Collections;

public final class BleProbe extends Activity {
    private BluetoothLeScanner scanner;
    private BluetoothAdapter adapter;
    private final Handler handler = new Handler();
    private static String hex(byte[] bytes) {
        if (bytes == null) return "null";
        StringBuilder result = new StringBuilder();
        for (byte value : bytes) result.append(String.format("%02x", value & 255));
        return result.toString();
    }
    private void report(String api, String address, String name, int rssi, byte[] bytes) {
        Log.i("OspreyBleProbe", api + " address=" + address + " name=" + name
              + " rssi=" + rssi + " data=" + hex(bytes));
    }
    private final ScanCallback modern = new ScanCallback() {
        @Override public void onScanResult(int type, ScanResult result) {
            ScanRecord record = result.getScanRecord();
            report("modern", result.getDevice().getAddress(),
                   record == null ? null : record.getDeviceName(), result.getRssi(),
                   record == null ? null : record.getBytes());
        }
        @Override public void onScanFailed(int error) { Log.e("OspreyBleProbe", "scan failed="+error); }
    };
    private final BluetoothAdapter.LeScanCallback legacy = (device, rssi, bytes) ->
        report("legacy", device.getAddress(), device.getName(), rssi, bytes);
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView view = new TextView(this);
        view.setText("Osprey BLE diagnostic: modern scan, then legacy scan. Ends in 30 seconds.");
        setContentView(view);
        adapter = BluetoothAdapter.getDefaultAdapter();
        scanner = adapter == null ? null : adapter.getBluetoothLeScanner();
        if (scanner == null) { Log.e("OspreyBleProbe", "scanner unavailable"); finish(); return; }
        scanner.startScan(Collections.emptyList(), new ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), modern);
        handler.postDelayed(() -> {
            scanner.stopScan(modern);
            Log.i("OspreyBleProbe", "legacy started="+adapter.startLeScan(legacy));
        }, 15000);
        handler.postDelayed(this::finish, 30000);
    }
    @Override public void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (scanner != null) scanner.stopScan(modern);
        if (adapter != null) adapter.stopLeScan(legacy);
        super.onDestroy();
    }
}
