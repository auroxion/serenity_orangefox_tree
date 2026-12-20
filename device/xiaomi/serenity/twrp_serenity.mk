# UNTESTED draft. OrangeFox uses the twrp_ product prefix with its fox_ manifests.
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota.mk)
$(call inherit-product, vendor/twrp/config/common.mk)
PRODUCT_DEVICE := serenity
PRODUCT_NAME := twrp_serenity
PRODUCT_BRAND := Redmi
PRODUCT_MODEL := Redmi A5
PRODUCT_MANUFACTURER := Xiaomi
PRODUCT_PLATFORM := ums9230
# Shown on the recovery About page; unset makes Fox print "Testing build (unofficial)".
OF_MAINTAINER := auroxion
