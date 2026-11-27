package com.max2idea.android.limbo.main;
import android.content.Context;
import android.graphics.Color;
import android.view.KeyEvent;
import android.view.KeyCharacterMap;
import android.view.View;
import android.view.inputmethod.*;
import android.widget.*;
import android.text.InputType;
import java.util.ArrayList;

public final class LimbKeyboard {
    public interface Sink { void key(int code, boolean down); }
    private final LimboSDLActivity activity;
    private final Sink sink;
    private final LinearLayout panel;
    private final ImeView ime;
    private final ArrayList<Integer> mods=new ArrayList<>();
    private final ArrayList<Button> modButtons=new ArrayList<>();

    public LimbKeyboard(LimboSDLActivity activity, LinearLayout root, Sink sink) {
        this.activity=activity;this.sink=sink;
        LinearLayout controls=new LinearLayout(activity);
        controls.setBackgroundColor(0xff20252e);
        Button pc=button("Clavier PC"), android=button("Clavier Android");
        controls.addView(pc,new LinearLayout.LayoutParams(0,dp(44),1));
        controls.addView(android,new LinearLayout.LayoutParams(0,dp(44),1));
        root.addView(controls,1);
        ime=new ImeView(activity);
        root.addView(ime,2,new LinearLayout.LayoutParams(1,1));
        panel=new LinearLayout(activity);panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackgroundColor(0xff1b1f28);
        ScrollView vertical=new ScrollView(activity);
        vertical.addView(panel);
        root.addView(vertical,3,new LinearLayout.LayoutParams(-1,dp(192)));
        vertical.setVisibility(View.GONE);
        pc.setOnClickListener(v->{
            hideIme();
            vertical.setVisibility(vertical.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE);
            if(vertical.getVisibility()==View.GONE) clearMods();
        });
        android.setOnClickListener(v->{
            vertical.setVisibility(View.GONE);clearMods();
            ime.requestFocus();
            ime.post(()->{
                InputMethodManager m=(InputMethodManager)activity.getSystemService(Context.INPUT_METHOD_SERVICE);
                m.restartInput(ime);m.showSoftInput(ime,InputMethodManager.SHOW_IMPLICIT);
            });
        });
        row("Esc:111 ↑:19 ↓:20 ←:21 →:22 Enter:66 Tab:61 Backspace:67");
        row("F1:131 F2:132 F3:133 F4:134 F5:135 F6:136 F7:137 F8:138 F9:139 F10:140 F11:141 F12:142");
        row("~:68 1:8 2:9 3:10 4:11 5:12 6:13 7:14 8:15 9:16 0:7 -:69 =:70");
        row("Q:45 W:51 E:33 R:46 T:48 Y:53 U:49 I:37 O:43 P:44 [:71 ]:72 \\:73");
        row("Caps:115 A:29 S:47 D:32 F:34 G:35 H:36 J:38 K:39 L:40 ;:74 ':75 Enter:66");
        row("Shift:59 Z:54 X:52 C:31 V:50 B:30 N:42 M:41 ,:55 .:56 /:76");
        row("Ctrl:113 Alt:57 Win:117 Space:62 Home:122 End:123 PgUp:92 PgDn:93 Del:112 Ins:124");
    }
    private int dp(int n){return (int)(activity.getResources().getDisplayMetrics().density*n+.5f);}
    private Button button(String text){
        Button b=new Button(activity);b.setText(text);b.setAllCaps(false);b.setTextSize(12);
        b.setMinWidth(0);b.setMinimumWidth(0);b.setPadding(dp(5),0,dp(5),0);
        b.setFocusable(false);return b;
    }
    private void row(String spec){
        HorizontalScrollView scroll=new HorizontalScrollView(activity);scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout row=new LinearLayout(activity);
        for(String token:spec.split(" ")){
            int colon=token.lastIndexOf(':');
            String label=token.substring(0,colon);
            final int code=Integer.parseInt(token.substring(colon+1));
            Button b=button(label);row.addView(b,new LinearLayout.LayoutParams(dp(label.length()>3?68:40),dp(39)));
            if(code==59||code==113||code==57||code==117){
                modButtons.add(b);
                b.setOnClickListener(v->{if(mods.contains(code)){mods.remove(Integer.valueOf(code));b.setActivated(false);b.setAlpha(1f);}else{mods.add(code);b.setActivated(true);b.setAlpha(.55f);}});
            }else b.setOnClickListener(v->tap(code));
        }
        scroll.addView(row);panel.addView(scroll);
    }
    private void clearMods(){mods.clear();for(Button b:modButtons){b.setActivated(false);b.setAlpha(1f);}}
    private void tap(int code){
        ArrayList<Integer> use=new ArrayList<>(mods);
        for(int m:use)sink.key(m,true);
        sink.key(code,true);sink.key(code,false);
        for(int i=use.size()-1;i>=0;i--)sink.key(use.get(i),false);
        clearMods();
    }
    private void hideIme(){
        ((InputMethodManager)activity.getSystemService(Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(ime.getWindowToken(),0);
        ime.clearFocus();
    }
    public void close(){hideIme();clearMods();}
    private void text(CharSequence chars){
        if(chars==null||chars.length()==0)return;
        KeyCharacterMap map=KeyCharacterMap.load(KeyCharacterMap.VIRTUAL_KEYBOARD);
        boolean unsupported=false;
        for(int i=0;i<chars.length();){
            int cp=Character.codePointAt(chars,i);i+=Character.charCount(cp);
            if(cp=='\n'){tap(KeyEvent.KEYCODE_ENTER);continue;}
            KeyEvent[] events=map.getEvents(Character.toChars(cp));
            if(events==null){unsupported=true;continue;}
            for(KeyEvent e:events)if(e.getAction()==KeyEvent.ACTION_DOWN||e.getAction()==KeyEvent.ACTION_UP)
                sink.key(e.getKeyCode(),e.getAction()==KeyEvent.ACTION_DOWN);
        }
        if(unsupported)Toast.makeText(activity,"Certains caractères ne sont pas disponibles sur le clavier invité.",Toast.LENGTH_SHORT).show();
    }
    private final class ImeView extends View{
        ImeView(Context c){super(c);setFocusable(true);setFocusableInTouchMode(true);}
        @Override public boolean onCheckIsTextEditor(){return true;}
        @Override public InputConnection onCreateInputConnection(EditorInfo info){
            info.inputType=InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS|InputType.TYPE_TEXT_FLAG_MULTI_LINE;
            info.imeOptions=EditorInfo.IME_FLAG_NO_EXTRACT_UI|EditorInfo.IME_ACTION_NONE;
            return new BaseInputConnection(this,false){
                private String composing="";
                @Override public boolean setComposingText(CharSequence value,int pos){composing=value.toString();return true;}
                @Override public boolean finishComposingText(){if(!composing.isEmpty()){text(composing);composing="";}return true;}
                @Override public boolean commitText(CharSequence value,int pos){composing="";text(value);return true;}
                @Override public boolean deleteSurroundingText(int before,int after){
                    if(!composing.isEmpty()){composing="";return true;}
                    for(int i=0;i<Math.min(before,100);i++)tap(KeyEvent.KEYCODE_DEL);
                    for(int i=0;i<Math.min(after,100);i++)tap(KeyEvent.KEYCODE_FORWARD_DEL);return true;
                }
                @Override public boolean deleteSurroundingTextInCodePoints(int before,int after){return deleteSurroundingText(before,after);}
                @Override public boolean sendKeyEvent(KeyEvent e){
                    if(e.getAction()==KeyEvent.ACTION_DOWN||e.getAction()==KeyEvent.ACTION_UP)
                        sink.key(e.getKeyCode(),e.getAction()==KeyEvent.ACTION_DOWN);
                    return true;
                }
                @Override public boolean performEditorAction(int action){tap(KeyEvent.KEYCODE_ENTER);return true;}
            };
        }
    }
}
