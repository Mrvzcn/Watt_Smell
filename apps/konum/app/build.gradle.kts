plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "com.wattsmell.konum"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        applicationId = "com.wattsmell.konum"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            optimization {
                enable = true
                packageScope = setOf("androidx.**", "kotlin.**", "kotlinx.**")
            }
        }
    }
    flavorDimensions += "surum"
    productFlavors {
        create("kokulu") {
            dimension = "surum"
            applicationIdSuffix = ".kokulu"
            manifestPlaceholders["uygulamaAdi"] = "Konum Kokulu"
        }
        create("temiz") {
            dimension = "surum"
            applicationIdSuffix = ".temiz"
            manifestPlaceholders["uygulamaAdi"] = "Konum Temiz"
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
}

dependencies {
    implementation(libs.androidx.activity.ktx)
    implementation(libs.androidx.appcompat)
    implementation(libs.androidx.constraintlayout)
    implementation(libs.androidx.core.ktx)
    implementation(libs.material)
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.junit)
}