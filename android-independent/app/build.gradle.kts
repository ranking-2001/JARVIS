plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "es.azulones.jarvismobile"
    compileSdk = 36
    androidResources { noCompress += "litertlm" }
    defaultConfig {
        applicationId = "es.azulones.jarvismobile"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        minSdk = 31
        targetSdk = 36
        versionCode = 5
        versionName = "1.0.0-alpha5"
    }
    buildTypes {
        create("call") {
            initWith(getByName("release"))
            applicationIdSuffix = ".call"
            versionNameSuffix = "-call"
            matchingFallbacks += listOf("release")
        }
    }
    sourceSets {
        getByName("debug").java.srcDir("src/offline/java")
        getByName("release").java.srcDir("src/offline/java")
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    testOptions { unitTests.isReturnDefaultValues = false }
}
kotlin { jvmToolchain(17) }
dependencies {
    implementation("net.java.dev.jna:jna:5.18.1@aar")
    implementation("com.alphacephei:vosk-android:0.3.75@aar")
    implementation("com.google.ai.edge.litertlm:litertlm-android:0.19.1")
    implementation("androidx.work:work-runtime-ktx:2.10.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.6.1")
    testImplementation("junit:junit:4.13.2")
}
