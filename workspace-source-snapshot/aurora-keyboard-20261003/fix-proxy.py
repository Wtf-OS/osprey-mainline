from pathlib import Path
import shutil
b=Path('/home/debian/osprey-port/lineage/frameworks/base')
p=b/'services/core/java/com/android/server/inputmethod/ZeroJankProxy.java'
s=p.read_text()
s=s.replace('import android.util.Slog;', 'import android.util.ExceptionUtils;\nimport android.util.Slog;')
old='''            if (result.result == InputBindResult.ResultCode.SUCCESS_WAITING_IME_SESSION) {
                InputMethodManagerService imms = ((InputMethodManagerService) mInner);
                synchronized (ImfLock.class) {
                    ClientState cs = imms.getClientStateLocked(client);
                    if (cs != null) {
                        imms.requestClientSessionLocked(cs, userId);
                        imms.requestClientSessionForAccessibilityLocked(cs);
                    }
                }
            }'''
assert s.count(old)==1
s=s.replace(old,'            requestClientSessionIfNeeded(result, client, userId);')
old='''        // Should never be called when flag is enabled i.e. when this proxy is used.
        return null;'''
new='''        // Legacy clients may have the proxy flag disabled in their boot framework.
        // Use the same queue as addClient and preserve Binder identity via offload.
        try {
            return CompletableFuture.supplyAsync(() -> {
                InputBindResult result = mInner.startInputOrWindowGainedFocus(startInputReason,
                        client, windowToken, startInputFlags, softInputMode, windowFlags,
                        editorInfo, inputConnection, remoteAccessibilityInputConnection,
                        unverifiedTargetSdkVersion, userId, imeDispatcher);
                requestClientSessionIfNeeded(result, client, userId);
                return result;
            }, this::offload).get();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while starting IME input", e);
        } catch (ExecutionException e) {
            throw ExceptionUtils.propagate(e.getCause());
        }'''
assert s.count(old)==1
s=s.replace(old,new)
anchor='''    @Override
    public void showInputMethodPickerFromClient'''
helper='''    private void requestClientSessionIfNeeded(InputBindResult result,
            IInputMethodClient client, @UserIdInt int userId) {
        if (result.result == InputBindResult.ResultCode.SUCCESS_WAITING_IME_SESSION) {
            InputMethodManagerService imms = ((InputMethodManagerService) mInner);
            synchronized (ImfLock.class) {
                ClientState cs = imms.getClientStateLocked(client);
                if (cs != null) {
                    imms.requestClientSessionLocked(cs, userId);
                    imms.requestClientSessionForAccessibilityLocked(cs);
                }
            }
        }
    }

'''
assert s.count(anchor)==1
s=s.replace(anchor,helper+anchor)
p.write_text(s)
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
shutil.copyfile(w/'aurora-keyboard-20261003/framework-before.jar',b/'../../out/target/product/osprey/system/framework/framework.jar')
shutil.copyfile(w/'aurora-keyboard-20261003/classpath-before.txt',w/'launch-measurements/phone-art-classpath-sha256.txt')
print('Patched ZeroJankProxy and restored local phone-matching framework manifest')
