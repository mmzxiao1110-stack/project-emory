package com.elephantgun.game;

import android.app.Activity;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.WebView;

/** One screen that shows the game page stored inside the app. */
public class MainActivity extends Activity {
    private WebView web;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        web = new WebView(this);
        web.setBackgroundColor(0xFF2E0B14);
        web.getSettings().setJavaScriptEnabled(true);
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    // Stop the game and its sound while the app is in the background.
    @Override protected void onPause() { web.onPause(); web.pauseTimers(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); web.resumeTimers(); web.onResume(); }

    // The back button hides the app instead of closing it, so a game is not lost by accident.
    @Override public void onBackPressed() { moveTaskToBack(true); }

    @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }
}
