plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "io.github.seanvogelcloud.terminologia"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.seanvogelcloud.terminologia"
        minSdk = 24
        targetSdk = 36
        versionCode = 17
        versionName = "0.6.11"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

// O conteúdo do app (telas e dados) é o mesmo do site: fica na raiz do repositório e é copiado
// para dentro do app na hora de compilar. Assim o dicionário é atualizado em um lugar só.
val conteudo = layout.buildDirectory.dir("conteudo")
val copiarConteudo by tasks.registering(Sync::class) {
    from(rootProject.projectDir.parentFile) {
        include("index.html", "manifest.webmanifest", "data/**", "icons/**")
    }
    into(conteudo.map { it.dir("www") })
}
android.sourceSets["main"].assets.srcDir(conteudo)
tasks.named("preBuild") { dependsOn(copiarConteudo) }

dependencies {
    implementation("androidx.core:core-ktx:1.17.0")
    implementation("androidx.activity:activity-ktx:1.12.4")
    implementation("androidx.webkit:webkit:1.15.0")
}
