package dev.mahdisml.webimmortalguards.ui.theme
import android.app.Activity
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat
private val SilanColorScheme=darkColorScheme(primary=Gold,onPrimary=Cinder,secondary=Green,onSecondary=Cinder,background=Cinder,onBackground=Silver,surface=GoodDark,onSurface=Silver,surfaceVariant=lightDark,onSurfaceVariant=SilverDark)
@Composable fun WebImmortalGuardsTheme(content: @Composable () -> Unit){
 val view=LocalView.current
 if(!view.isInEditMode){SideEffect{val window=(view.context as Activity).window;window.statusBarColor=Cinder.toArgb();window.navigationBarColor=Cinder.toArgb();WindowCompat.getInsetsController(window,view).isAppearanceLightStatusBars=false}}
 MaterialTheme(colorScheme=SilanColorScheme,typography=Typography,content=content)
}
