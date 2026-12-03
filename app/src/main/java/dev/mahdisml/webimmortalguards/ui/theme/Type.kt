package dev.mahdisml.webimmortalguards.ui.theme
import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import dev.mahdisml.webimmortalguards.R
val Vazirmatn=FontFamily(Font(R.font.vazirmatn_regular))
val Ubuntu_Regular=Vazirmatn
val Roboto_Medium=Vazirmatn
val Typography=Typography(
 displayLarge=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Bold,fontSize=32.sp,lineHeight=42.sp),
 headlineLarge=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Bold,fontSize=26.sp,lineHeight=36.sp),
 headlineMedium=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.SemiBold,fontSize=22.sp,lineHeight=32.sp),
 titleLarge=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.SemiBold,fontSize=18.sp,lineHeight=28.sp),
 titleMedium=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Medium,fontSize=16.sp,lineHeight=26.sp),
 bodyLarge=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Normal,fontSize=15.sp,lineHeight=26.sp),
 bodyMedium=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Normal,fontSize=13.sp,lineHeight=22.sp),
 bodySmall=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Normal,fontSize=11.sp,lineHeight=18.sp),
 labelLarge=TextStyle(fontFamily=Vazirmatn,fontWeight=FontWeight.Medium,fontSize=13.sp,lineHeight=20.sp))
