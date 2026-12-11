//! # Pallet SovCoin Mint
//! Enforces the 100,000,000 SOV hard cap and golden ratio (phi) epoch decay curves.
//! Author: Michael Joseph Sandford (Node 1121)

#![cfg_attr(not(feature = "std"), no_std)]

use frame_support::pallet_prelude::*;
use frame_system::pallet_prelude::*;

#[frame_support::pallet]
pub mod pallet {
    use super::*;

    pub const HARD_CAP: u128 = 100_000_000_000_000_000_000_000_000; // 100M SOV with 18 decimals
    pub const PHI_SCALER_NUM: u128 = 1000;
    pub const PHI_SCALER_DEN: u128 = 1618; // approx golden ratio phi (1.618)

    #[pallet::pallet]
    pub struct Pallet<T>(_);

    #[pallet::config]
    pub trait Config: frame_system::Config {
        type RuntimeEvent: From<Event<Self>> + IsType<<Self as frame_system::Config>::RuntimeEvent>;
    }

    #[pallet::storage]
    #[pallet::getter(fn total_minted)]
    pub type TotalMinted<T: Config> = StorageValue<_, u128, ValueQuery>;

    #[pallet::storage]
    #[pallet::getter(fn current_epoch_reward)]
    pub type CurrentEpochReward<T: Config> = StorageValue<_, u128, ValueQuery>;

    #[pallet::event]
    #[pallet::generate_deposit(pub(super) fn deposit_event)]
    pub enum Event<T: Config> {
        EpochMinted { epoch: u32, amount: u128 },
        HardCapReached,
    }

    #[pallet::call]
    impl<T: Config> Pallet<T> {
        #[pallet::call_index(0)]
        #[pallet::weight(10_000)]
        pub fn trigger_epoch_decay(origin: OriginFor<T>, epoch: u32) -> DispatchResult {
            ensure_root(origin)?;
            let current = Self::current_epoch_reward();
            let next_reward = (current * PHI_SCALER_NUM) / PHI_SCALER_DEN;
            let minted = Self::total_minted();
            if minted + next_reward <= HARD_CAP {
                CurrentEpochReward::<T>::put(next_reward);
                TotalMinted::<T>::put(minted + next_reward);
                Self::deposit_event(Event::EpochMinted { epoch, amount: next_reward });
            } else {
                Self::deposit_event(Event::HardCapReached);
            }
            Ok(())
        }
    }
}
