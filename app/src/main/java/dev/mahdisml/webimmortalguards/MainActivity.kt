package dev.mahdisml.webimmortalguards
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import dev.mahdisml.webimmortalguards.core.AppCore
import dev.mahdisml.webimmortalguards.ui.MainViewModel
import dev.mahdisml.webimmortalguards.ui.theme.*

private val Page = Color(0xFF071426)
private val Panel = Color(0xFF10213A)
private val PanelSoft = Color(0xFF142945)
private val Accent = Color(0xFF35D6E8)
private val AccentGreen = Color(0xFF45D69A)
private val TextMain = Color(0xFFF2F7FC)
private val TextMuted = Color(0xFFA8B8CA)

class MainActivity : ComponentActivity() {
 override fun onCreate(savedInstanceState: Bundle?) { super.onCreate(savedInstanceState); setContent {
  val ctx=LocalContext.current; val vm:MainViewModel=viewModel()
  LaunchedEffect(Unit){ vm.checkPageState(ctx) }
  CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {
   WebImmortalGuardsTheme { Surface(Modifier.fillMaxSize(),color=Page) {
    when(vm.pageState){0->Greeting();1->Home();2->Settings()}
   }}
  }
 }}
}
@Composable fun Greeting() {
 val ctx=LocalContext.current; val vm:MainViewModel=viewModel()
 Column(Modifier.fillMaxSize().background(Page).verticalScroll(rememberScrollState()).padding(28.dp),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.Center){
  BrandMark(Modifier.size(132.dp)); Spacer(Modifier.height(28.dp))
  Text(Strings.app_name,color=TextMain,fontSize=28.sp,fontWeight=FontWeight.Bold)
  Spacer(Modifier.height(14.dp))
  Text(Strings.greeting_text,color=TextMuted,fontSize=15.sp,lineHeight=27.sp,textAlign=TextAlign.Center)
  Spacer(Modifier.height(30.dp))
  Button(onClick={vm.greetingsDone(ctx)},modifier=Modifier.fillMaxWidth().height(54.dp),shape=RoundedCornerShape(18.dp),colors=ButtonDefaults.buttonColors(containerColor=Accent,contentColor=Page)){Text("متوجه شدم",fontWeight=FontWeight.Bold)}
 }
}
@Composable fun Home() {
 val ctx=LocalContext.current; val vm:MainViewModel=viewModel()
 LaunchedEffect(Unit){vm.checkVpnState(ctx);vm.loadConnectionMode(ctx)}
 var firstResume by remember{mutableStateOf(true)}
 AppCore.OnLifecycleEvent(onEvent = { _, event ->
  if (event == Lifecycle.Event.ON_RESUME) {
   if (!firstResume) vm.checkVpnState(ctx) else firstResume = false
  }
 })
 Column(Modifier.fillMaxSize().background(Page).verticalScroll(rememberScrollState()).padding(horizontal=22.dp,vertical=24.dp),horizontalAlignment=Alignment.CenterHorizontally){
  Row(Modifier.fillMaxWidth(),verticalAlignment=Alignment.CenterVertically){
   BrandMark(Modifier.size(48.dp)); Spacer(Modifier.width(12.dp))
   Column(Modifier.weight(1f)){Text(Strings.app_name,color=TextMain,fontSize=20.sp,fontWeight=FontWeight.Bold);Text("محافظ هوشمند DNS",color=TextMuted,fontSize=12.sp)}
   TextButton(onClick={vm.pageState=2}){Text("تنظیمات",color=Accent)}
  }
  Spacer(Modifier.height(28.dp))
  Card(Modifier.fillMaxWidth(),shape=RoundedCornerShape(28.dp),colors=CardDefaults.cardColors(containerColor=Panel)){
   Column(Modifier.fillMaxWidth().padding(24.dp),horizontalAlignment=Alignment.CenterHorizontally){
    Text("وضعیت سرویس",color=TextMuted,fontSize=14.sp);Spacer(Modifier.height(20.dp))
    Box(Modifier.size(112.dp).clip(CircleShape).background(PanelSoft),contentAlignment=Alignment.Center){BrandMark(Modifier.size(78.dp))}
    Spacer(Modifier.height(20.dp))
    Text(if(vm.vpnState)"محافظت فعال است" else "محافظت غیرفعال است",color=if(vm.vpnState)AccentGreen else TextMain,fontSize=20.sp,fontWeight=FontWeight.Bold)
    Spacer(Modifier.height(8.dp))
    Text(if(vm.vpnState)"درخواست اتصال ثبت شده یا سرویس آماده است" else "برای شروع، کلید اتصال را روشن کنید",color=TextMuted,fontSize=12.sp,textAlign=TextAlign.Center)
    Spacer(Modifier.height(22.dp))
    Switch(checked=vm.vpnState,onCheckedChange={vm.setVpnState(ctx)},modifier=Modifier.height(48.dp),colors=SwitchDefaults.colors(checkedThumbColor=Page,checkedTrackColor=AccentGreen,uncheckedThumbColor=TextMuted,uncheckedTrackColor=PanelSoft,uncheckedBorderColor=TextMuted))
    Spacer(Modifier.height(10.dp));Text(if(vm.vpnState)"برای قطع محافظت، کلید را خاموش کنید" else "اتصال DNS امن",color=TextMuted,fontSize=12.sp)
   }
  }
  Spacer(Modifier.height(18.dp))
  Card(Modifier.fillMaxWidth(),shape=RoundedCornerShape(22.dp),colors=CardDefaults.cardColors(containerColor=Panel)){
   Row(Modifier.fillMaxWidth().padding(18.dp),verticalAlignment=Alignment.CenterVertically){
    Column(Modifier.weight(1f)){Text("حالت DNS",color=TextMuted,fontSize=12.sp);Spacer(Modifier.height(5.dp));Text(if(vm.connectionMode=="server")Strings.setting_mode_server else Strings.setting_1_1,color=TextMain,fontSize=15.sp,fontWeight=FontWeight.SemiBold)}
    TextButton(onClick={vm.pageState=2}){Text("تغییر",color=Accent)}
   }
  }
  Spacer(Modifier.height(18.dp))
  Text("سیلانگارد فقط درخواست‌های DNS را محافظت می‌کند؛ VPN کامل نیست و IP را مخفی نمی‌کند.",Modifier.fillMaxWidth().padding(horizontal=8.dp),color=TextMuted,fontSize=11.sp,lineHeight=20.sp,textAlign=TextAlign.Center)
  Spacer(Modifier.height(16.dp));Text("نسخه ${Strings.version}",color=TextMuted.copy(alpha=.7f),fontSize=11.sp)
 }
}
@Composable fun Settings() {
 val vm:MainViewModel=viewModel();val ctx=LocalContext.current
 LaunchedEffect(Unit){vm.loadConnectionMode(ctx)}
 BackHandler{vm.pageState=1}
 Column(Modifier.fillMaxSize().background(Page).verticalScroll(rememberScrollState()).padding(horizontal=22.dp,vertical=24.dp)){
  Row(verticalAlignment=Alignment.CenterVertically){TextButton(onClick={vm.pageState=1}){Text("بازگشت",color=Accent)};Spacer(Modifier.width(8.dp));Text("تنظیمات",color=TextMain,fontSize=22.sp,fontWeight=FontWeight.Bold)}
  Spacer(Modifier.height(26.dp))
  Card(Modifier.fillMaxWidth(),shape=RoundedCornerShape(24.dp),colors=CardDefaults.cardColors(containerColor=Panel)){
   Column(Modifier.fillMaxWidth().padding(20.dp)){
    Text("انتخاب DNS",color=TextMain,fontSize=17.sp,fontWeight=FontWeight.Bold);Spacer(Modifier.height(7.dp))
    Text("روش استفاده از سرویس DNS را انتخاب کنید.",color=TextMuted,fontSize=12.sp);Spacer(Modifier.height(18.dp))
    ModeOption(Strings.setting_1_1,"استفاده از مسیر پیش‌فرض برنامه",vm.connectionMode=="default"){if(vm.connectionMode!="default")vm.toggleConnectionMode(ctx)}
    Spacer(Modifier.height(10.dp))
    ModeOption(Strings.setting_mode_server,"سنجش و انتخاب خودکار DNS معتبر و پاسخ‌گو",vm.connectionMode=="server"){if(vm.connectionMode!="server")vm.toggleConnectionMode(ctx)}
   }
  }
  Spacer(Modifier.height(16.dp))
  Card(Modifier.fillMaxWidth(),shape=RoundedCornerShape(24.dp),colors=CardDefaults.cardColors(containerColor=Panel)){
   Column(Modifier.padding(20.dp)){Text("دربارهٔ سیلانگارد",color=TextMain,fontSize=16.sp,fontWeight=FontWeight.Bold);Spacer(Modifier.height(8.dp));Text("این برنامه برای محافظت از درخواست‌های DNS طراحی شده است. ترافیک عمومی برنامه‌ها را تونل نمی‌کند و دسترسی به سرویس‌های مسدودشده را تضمین نمی‌کند.",color=TextMuted,fontSize=12.sp,lineHeight=22.sp)}
  }
  Spacer(Modifier.height(30.dp))
  Column(Modifier.fillMaxWidth(),horizontalAlignment=Alignment.CenterHorizontally){BrandMark(Modifier.size(62.dp));Spacer(Modifier.height(10.dp));Text(Strings.app_name,color=TextMain,fontWeight=FontWeight.SemiBold,fontSize=15.sp);Text("نسخه ${Strings.version}",color=TextMuted,fontSize=11.sp)}
 }
}
@Composable private fun ModeOption(title:String,description:String,selected:Boolean,onClick:()->Unit){
 Surface(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).clickable(onClick=onClick),color=if(selected)Accent.copy(alpha=.10f) else PanelSoft,shape=RoundedCornerShape(18.dp),border=if(selected)androidx.compose.foundation.BorderStroke(1.dp,Accent.copy(alpha=.65f)) else null){
  Row(Modifier.padding(15.dp),verticalAlignment=Alignment.CenterVertically){
   Column(Modifier.weight(1f)){Text(title,color=TextMain,fontSize=14.sp,fontWeight=FontWeight.SemiBold);Spacer(Modifier.height(4.dp));Text(description,color=TextMuted,fontSize=11.sp,lineHeight=18.sp)}
   RadioButton(selected=selected,onClick=onClick,colors=RadioButtonDefaults.colors(selectedColor=Accent,unselectedColor=TextMuted))
  }
 }
}
@Composable private fun BrandMark(modifier:Modifier=Modifier){
 Image(painter=painterResource(id=R.drawable.ic_silangard_launcher_foreground),contentDescription=Strings.app_name,modifier=modifier)
}
