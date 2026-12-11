// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title SovCoin ERC-20 & Sovereign Access Control Contract
 * @author Michael Joseph Sandford (Node 1121)
 * @notice Enforces role-based automation gating and tiered identity verification
 * for the ArcaneXus MorningStar AiOsHeLL ecosystem.
 */

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";

contract SovCoin is ERC20, AccessControl {
    bytes32 public constant EXECUTOR_ROLE = keccak256("EXECUTOR_ROLE");
    bytes32 public constant GOVERNOR_ROLE = keccak256("GOVERNOR_ROLE");

    uint256 public constant TIER_1_THRESHOLD = 1_000 * 10**18;  // 1,000 SOV: Basic Node
    uint256 public constant TIER_2_THRESHOLD = 10_000 * 10**18; // 10,000 SOV: Sovereign Validator

    event ActionExecuted(address indexed operator, string actionType, uint256 timestamp);
    event TelemetryMinted(address indexed validator, uint256 amount, uint256 timestamp);

    constructor(uint256 initialSupply) ERC20("SovCoin", "SOV") {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(GOVERNOR_ROLE, msg.sender);
        _grantRole(EXECUTOR_ROLE, msg.sender);
        _mint(msg.sender, initialSupply * 10**decimals());
    }

    function getIdentityTier(address account) public view returns (uint8) {
        uint256 balance = balanceOf(account);
        if (balance >= TIER_2_THRESHOLD) return 2;
        if (balance >= TIER_1_THRESHOLD) return 1;
        return 0;
    }

    function executeSystemAction(address targetUser, string memory actionType)
        external
        onlyRole(EXECUTOR_ROLE)
    {
        require(getIdentityTier(targetUser) >= 1, "SovCoin: Insufficient identity tier for execution");
        emit ActionExecuted(targetUser, actionType, block.timestamp);
    }

    function mintTelemetryReward(address validator, uint256 amount)
        external
        onlyRole(GOVERNOR_ROLE)
    {
        _mint(validator, amount);
        emit TelemetryMinted(validator, amount, block.timestamp);
    }
}
